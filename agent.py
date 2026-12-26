import os
import platform
from dotenv import load_dotenv
from google import genai
from google.genai import types
from mcp import Client, types as mcp_types

load_dotenv()

#Analogus to model = ChatGoogleGenerativeAI(model="gemini-3.5-flash") in langchain, the above line initializes the Google Generative AI client with the API key from the environment variables, though the model selection is still left.
ai = genai.Client(api_key=os.getenv("GEMINI_API_KEY")) 
MODEL_NAME = "gemini-3.5-flash-lite"  # Specify the model name here

def send_mcp_tools_to_llm(mcp_tools) -> list:
    """Send the list of tools available on the MCP server to the Gemini model."""
    declarations = [] #The name declarations is chosen because the list will contain function declarations for each tool, which will be sent to the LLM for processing. 
    
    for tool in mcp_tools:
        description = tool.description

        #Create a function declaration for each tool, including its name, description, and input schema.
        mcp_tool_declaration = types.FunctionDeclaration(
                name = tool.name,
                description = tool.description or "",
                parameters = tool.input_schema,
            )
        
        declarations.append(mcp_tool_declaration)

    #The below return statement is particularly used because the Gemini model expects a list of Tool objects, each containing function declarations. All the custom functions (tools) from the MCP server are encapsulated in a Tool object and returned as a list to be sent to the Gemini model for processing.
    return [types.Tool(function_declarations=declarations)]

# 1.
async def get_llm_instructions(content, config):
    """Send a prompt to Gemini, get instructions regarding the prompt"""

    #Create a request to the LLM with the user prompt and the list of tools available on the MCP server.
    #Ask llm what to do with the user prompt and the list of tools available on the MCP server(The list of tools is passed on along with the config itself). The LLM will decide whether to call a tool or generate a response based on the user prompt and the available tools.
    result_1 = ai.models.generate_content(
        model=MODEL_NAME,
        contents=content, 
        config=config,
    )

    #The response might look like this:
    # {
    #     "candidates": [
    #         {
    #         "content": {
    #             "role": "model",
    #             "parts": [
    #             {
    #                 "functionCall": {
    #                 "id": "call_123",
    #                 "name": "get_battery_status",
    #                 "args": {}
    #                 }
    #             }
    #             ]
    #         }
    #         }
    #     ]
    # }

    return result_1

# 2.
async def run_mcp_tool(mcp_client: Client, mcp_tool_call):
    """Execute the requested MCP tool and return structured data or text."""
    mcp_tool_name = mcp_tool_call.name
    mcp_tool_args = mcp_tool_call.args
    print(f"[Sloth] Calling MCP tool: {mcp_tool_name} with args: {mcp_tool_args}")

    #Call the requested tool from the MCP server using the mcp_client instance and return the result.
    mcp_tool_result = await mcp_client.call_tool(mcp_tool_name, mcp_tool_args)
    if mcp_tool_result.is_error:
        texts = [c.text for c in mcp_tool_result.content if isinstance(c, mcp_types.TextContent)]
        return {"error": " ".join(texts) or "tool failed"}
    
    if mcp_tool_result.structured_content is not None:
        #If the server returns a structured output, it will look something like this:  
            # mcp_tool_result = CallToolResult(
            #     content=[
            #         TextContent(
            #             type="text",
            #             text='{"percent": 82, "charging": false}'
            #         )
            #     ],
            #     structured_content={
            #         "percent": 82,
            #         "charging": False
            #     },
            #     is_error=False,
            # )
        mcp_tool_output = mcp_tool_result.structured_content
        return mcp_tool_output
    
    else:
        #If the server does not return a structure output, it will look something like this:
            # mcp_tool_result = CallToolResult(
            #     content=[
            #         TextContent(
            #             type="text",
            #             text="Battery is at 82% and currently not charging."
            #         )
            #     ],
            #     structured_content=None,
            #     is_error=False,
            # )
        text_content = []
        for item in mcp_tool_result.content:
            if isinstance(item, mcp_types.TextContent):
                text_content.append(item.text)
        mcp_tool_output = text_content
        return mcp_tool_output

    #In our case, the server is in our control, and thus most of the times it returns a structured output, but in case of any error or unexpected behavior, the server might return a text response instead of a structured output. Thus, we handle both cases here.

# 3.

async def send_mcp_tool_result_to_llm(user_prompt: str, instructions_from_llm, mcp_tool_name: str, mcp_tool_output, config):
    """[NOT IN USE AS OF DEC 25, 2026] Send the result of the executed MCP tool back to Gemini for further processing."""

    #types.Content is a class that represents the content of a message in the Gemini model. It can be used to create messages with different roles (user, model, system) and different types of content (text, function call, etc.). In this case, we are creating a user message with the user prompt as text content.
    #types.Part is a class that represents a part of the content of a message in the Gemini model. It can be used to create different types of content (text, function call, etc.) and add them to the message. In this case, we are creating a text part with the user prompt as text content.
    
    user_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=user_prompt)]
    )

    model_message = instructions_from_llm.candidates[0].content #instructios_from_llm is the response from the LLM that contains the instructions on what to do with the user prompt and the available tools. We extract the content of the first candidate from the response and use it as the model message.

    tool_message = types.Content(
        role="user",
        parts=[
            types.Part.from_function_response(
                name=mcp_tool_name,
                response={"result":mcp_tool_output}
            )
        ],
    )

    conversation = [user_message, model_message, tool_message]

    final_response = ai.models.generate_content(
        model=MODEL_NAME,
        contents=conversation,
        config=config,
    ) 
    #The final response needs config because the LLM needs to know what tools are available for further processing of the conversation. The config contains the list of tools (function declarations) that can be used by the LLM to generate a response based on the conversation.
    return final_response.text

MAX_HISTORY = 10
MAX_TOOL_STEPS = 10
conversation_history = []

def summarize_history(history: list[str]) -> str:
    """Ask Gemini to compress the current conversation history into a short summary."""
    joined_history = "\n".join(history)
    prompt = (
        "Summarize the following conversation concisely, keeping key facts, decisions, file paths, and context needed to continue the chat:\n\n"
        f"{joined_history}"
    )

    response = ai.models.generate_content(
        model=MODEL_NAME, 
        contents=prompt,
    )
    return response.text.strip() if response.text else ""

def add_to_history(role: str, message: str):
    """Append a message and trigger summarization once 10 entries are reached."""
    global conversation_history #as conversation_history is global there is no need of returning it in a variable
    conversation_history.append(f"{role}: {message}")
    if len(conversation_history) >= MAX_HISTORY:
        summary = summarize_history(conversation_history)
        # Put the summary at index 0 so new messages fill starting at index 1
        conversation_history = [f"Summary of earlier conversation: {summary}"]

async def ask_llm(mcp_client: Client, mcp_tools: list, user_prompt: str):
    """Send a prompt to Gemini with a conversation history, run an MCP tool if requested, and return the reply."""
    # GenerateContentConfig configures how the LLM generates a response. It includes parameters such as temperature, max_output_tokens, system_instruction, stop_sequences, and the list of tools (function declarations) available to the LLM. (The model name is passed separately to generate_content.)
    config = types.GenerateContentConfig(
        tools=mcp_tools,
        system_instruction=f"You are Sloth, running directly on the user's {platform.platform()} laptop.",
    )

    if conversation_history:
        prompt_with_context = "\n".join(
            conversation_history + [f"User: {user_prompt}"]
        )
    else:
        prompt_with_context = user_prompt

    conversation = [
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=prompt_with_context)],
        )
    ]

    final_response = None

    for step in range(MAX_TOOL_STEPS):
        result = await get_llm_instructions(conversation, config)

        #A view of how result can look
        #{
        #   "candidates": [
        #     {
        #       "content": {
        #         "role": "model",
        #         "parts": [
        #           {
        #             "text": "Let me check that directory for you."
        #           },
        #           {
        #             "functionCall": {
        #               "name": "list_directory",
        #               "args": {
        #                 "path": "~/Desktop/sloth"
        #               }
        #             }
        #           }
        #         ]
        #       }
        #     }
        #   ]
        # }

        model_content = result.candidates[0].content

        tool_calls = []

        for part in model_content.parts:
            if part.function_call:
                tool_calls.append(part.function_call)
    
        if not tool_calls:
            text_parts = []

            for part in model_content.parts:
                if part.text:
                    text_parts.append(part.text)

            if text_parts:
                final_response = "\n".join(text_parts).strip()
            else:
                final_response = None

            break
        
        conversation.append(model_content)

        tool_response_parts = []
        for mcp_tool_call in tool_calls:
            mcp_tool_output = await run_mcp_tool(mcp_client, mcp_tool_call)
    
            tool_response_parts.append(
                types.Part.from_function_response(
                    name=mcp_tool_call.name,
                    response={"result":mcp_tool_output},
                )
            )

        conversation.append(
            types.Content(
                role="user",
                parts=tool_response_parts
            )
        )

    if not final_response:
        final_response = f"I hit my {MAX_TOOL_STEPS}-step tool limit before finishing that request."

    add_to_history("User", user_prompt)
    add_to_history("Sloth", final_response or "")
    
    return final_response
    


