from mcp.server import MCPServer
from tools.system import get_battery_status

mcp = MCPServer("Sloth_Laptop")

@mcp.tool()
def ping() -> str:
    """Check if the server is alive and responding."""
    return "Pong!"

mcp.tool()(get_battery_status)

mcp.run(transport="streamable-http")