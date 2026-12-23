import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from mcp import Client

load_dotenv()

ai = genai.Client(api_key=os.getenv("GEMINI_API_KEY")) 
#Analogus to model = ChatGoogleGenerativeAI(model="gemini-3.5-flash") in langchain, the above line initializes the Google Generative AI client with the API key from the environment variables, though the model selection is still left.
MODEL_NAME = "gemini-3.5-flash-lite"  # Specify the model name here

def send_mcp_tools_to_llm(mcp_tools) -> list:
    """Send the list of tools available on the MCP server to the Gemini model."""
    declarations = [] #The name declarations is chosen because the list will contain function declarations for each tool, which will be sent to the LLM for processing. 
    
    for tool in mcp_tools:
        description = tool.description
        if description is None:
            description = ""

        #Create a function declaration for each tool, including its name, description, and input schema.
        mcp_tool_declaration = [
            types.FunctionDeclaration(
                name = tool.name,
                description = tool.description or "",
                parameters = tool.input_schema,
            )
        ]
        declarations.append(mcp_tool_declaration)

    #The below return statement is particularly used because the Gemini model expects a list of Tool objects, each containing function declarations. All the custom functions (tools) from the MCP server are encapsulated in a Tool object and returned as a list to be sent to the Gemini model for processing.
    return [type.Tool(function_declarations=declarations)]

async def ask_llm(mcp_client: Client, mcp_tools: list, user_prompt: str) -> str:
    """Send a prompt to Gemini, run an MCP tool if requested, and return the reply."""

    #Create a request to the LLM with the user prompt and the list of tools available on the MCP server.
    
    #GenerateContentConfig is a configuration object that specifies the llm how to generate content based on the user prompt and the list of tools available on the MCP server. It includes parameters such as the model name, temperature, max output tokens, the list of tools (function declarations) that can be used by the LLM and many more to generate a response.
    config = types.GenerateContentConfig(tools=mcp_tools)

    #Ask llm what to do with the user prompt and the list of tools available on the MCP server. The LLM will decide whether to call a tool or generate a response based on the user prompt and the available tools.
    result_1 = ai.models.generate_content(
        model=MODEL_NAME,
        contents=user_prompt, 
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

    #Check if the LLM has requested to call a tool from the MCP server. If not then just print the text response from the LLM. If yes then call the requested tool from the MCP server and return the result.

    if result_1.candidates[0].content.parts[0].function_call:

        tool_call = result_1.candidates[0].content.parts[0].function_call
        print(f"[Sloth] Calling MCP tool: {tool_name} with args: {tool_args}")

        tool_name = result_1.candidates[0].content.parts[0].function_call.name
        tool_args = result_1.candidates[0].content.parts[0].function_call.args

        #Call the requested tool from the MCP server using the mcp_client instance and return the result.
        mcp_tool_result = await mcp_client.call_tool(tool_name, tool_args)
        return mcp_tool_result
    
    else:
        #Return the text response from the LLM if no tool is requested to be called.
        return result_1.candidates[0].content.parts[0].text
    
    if mcp_tool_result is not None:

        #If the server returns a structured output, it will look something like this:  
            # mcp_result = CallToolResult(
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

        return mcp_tool_result.structured_content
    
    else:

        #If the server does not return a structure output, it will look something like this:

            # mcp_result = CallToolResult(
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
        for item in mcp_result.content:
            if isinstance(item, types.TextContent):
                text_content.append(item.text)
        return text_content

    #In our case, the server is in our control as well, and thus most of the times it return a structured output, but in case of any error or unexpected behavior, the server might return a text response instead of a structured output. Thus, we handle both cases here.