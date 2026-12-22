import asyncio
from mcp import Client

async def main():
    async with Client("http://127.0.0.1:8000/mcp") as mcp_client:
        response = await mcp_client.list_tools() #list_tools() is a method that retrieves the list of tools available on the server

        #This is the request that is sent to the server to retrieve the list of tools available on the server
        # {
        #     "jsonrpc": "2.0",
        #     "id": 2,
        #     "method": "tools/list",
        #     "params": 
        #     {
        #         "_meta": 
        #         {
        #         "progressToken": 2
        #         }
        #     }
        # }

        #This is the response that is received from the server after sending the request to retrieve the list of tools available on the server

    #     {
    #     "jsonrpc": "2.0",
    #     "id": 2,
    #     "result": {
    #         "tools": [
    #         {
    #             "description": "Check if the server is alive and responding.",
    #             "inputSchema": {
    #             "properties": {},
    #             "type": "object"
    #             },
    #             "name": "ping",
    #             "outputSchema": {
    #             "properties": {
    #                 "result": {
    #                 "type": "string"
    #                 }
    #             },
    #             "required": [
    #                 "result"
    #             ],
    #             "type": "object"
    #             }
    #         },
    #         {
    #             "description": "Get the current battery status of the system.",
    #             "inputSchema": {
    #             "properties": {},
    #             "type": "object"
    #             },
    #             "name": "get_battery_status"
    #         }
    #         ]
    #     }
    # }

        print("Connected! Tools available on the server:")
        for tools in response.tools:
            print(f" - {tools.name}")

            #Calling tools from the server using the mcp_client instance
            result = await mcp_client.call_tool("get_battery_status", {}) #call_tool() is a method that calls the specified tool on the server and returns the result, the empty dictionary {} is passed as the input parameters for the tool since get_battery_status does not require any input parameters
            print(result)
            
if __name__ == "__main__":
    asyncio.run(main())