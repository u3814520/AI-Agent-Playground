from mcp.server.fastmcp import FastMCP

# 建立 MCP Server
mcp = FastMCP("lab-server")

def main():
    mcp.run(transport="stdio")

if __name__ == "__main__":
    main()
