from mcp.server import MCPServer
from tools.system import get_battery_status
from tools.file_tools.L0_read import list_directory, read_file, get_file_info, search_files
from tools.file_tools.L1_organize import create_directory, move_path, copy_path, rename_path
from tools.file_tools.L2_write import write_file, append_to_file, replace_in_file
from tools.file_tools.L3_delete import send2trash, delete_directory, delete_file
from tools.file_tools.send_file import send_file
from tools.system_tools.L0_status import get_network_info, get_system_status, get_top_processes
from tools.system_tools.L1_desktop import get_clipboard, set_clipboard, open_url
from tools.whatsapp_tools.prepare_message import prepare_whatsapp_message
from.tools.system_tools.take_screenshot import take_screenshot

mcp = MCPServer("Sloth_Laptop")

@mcp.tool()
def ping() -> str:
    """Check if the server is alive and responding."""
    return "Pong!"

#The following code is commented out because it is not needed for the current implementation of the server. It is kept here in case an inline definition is needed.
# @mcp.tool()
# def get_battery_status() -> dict:
#     """Get the current battery status of the system."""
#     return {"level": 80, "charging": True}

mcp.tool()(get_battery_status)
mcp.tool()(list_directory)
mcp.tool()(read_file)
mcp.tool()(get_file_info)
mcp.tool()(search_files)
mcp.tool()(create_directory)
mcp.tool()(move_path)
mcp.tool()(copy_path)
mcp.tool()(rename_path)
mcp.tool()(write_file)
mcp.tool()(append_to_file)
mcp.tool()(replace_in_file)
mcp.tool()(send2trash)
mcp.tool()(delete_file)
mcp.tool()(delete_directory)
mcp.tool()(get_top_processes)
mcp.tool()(get_system_status)
mcp.tool()(get_network_info)
mcp.tool()(get_clipboard)
mcp.tool()(set_clipboard)
mcp.tool()(open_url)
mcp.tool()(prepare_whatsapp_message)
mcp.tool()(send_file)
mcp.tool()(take_screenshot)

mcp.run(transport="streamable-http")