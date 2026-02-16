from mcp.server.fastmcp import FastMCP

# Create an instance of FastMCP
mcp = FastMCP("My MCP Server", "1.0.0")

# Create a simple tool
@mcp.tool()
def greet(name: str) -> str:
    """Greet a user"""
    return f"Hello, {name}!"

# Add a simple resource
@mcp.resource("hello://")
def get_hello() -> str:
    """Get a hello message"""
    return "Hello, MCP Server!"

# 加上這段來啟動 server（這是關鍵！）
if __name__ == "__main__":
    mcp.run()