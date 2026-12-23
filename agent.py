import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from mcp import Client

load_dotenv()

ai = genai.Client(api_key=os.getenv("GENAI_API_KEY")) 
#Analogus to model = ChatGoogleGenerativeAI(model="gemini-3.5-flash") in langchain, this line initializes the Google Generative AI client with the API key from the environment variables, though the model selection is still left.
MODEL_NAME = "gemini-3.5-flash-lite"  # Specify the model name here

def send_mcp_tools_to_gemini(mcp_tools) -> list:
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

    return [type.Tool(function_declarations=declarations)]