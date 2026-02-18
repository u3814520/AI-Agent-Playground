from fastmcp import FastMCP
from datetime import datetime

# 建立 MCP Server
mcp = FastMCP("OrderServer")

# 模擬訂單資料
orders = [
    {"id": 1001, "customer": "王小美", "order_date": "2025-06-01", "total": 1299, "status": "已出貨"},
    {"id": 1002, "customer": "陳錢錢", "order_date": "2025-06-03", "total": 2599, "status": "處理中"},
    {"id": 1003, "customer": "阿士伯", "order_date": "2025-06-05", "total": 499,  "status": "已取消"},
]

@mcp.tool(description="Query order data by order ID")
def get_order_by_id(order_id: int) -> dict:
    """依訂單編號查詢訂單"""
    for order in orders:
        if order["id"] == order_id:
            return order
    return {"error": f"找不到訂單編號 {order_id}"}

@mcp.tool(description="Query order list by customer name keyword")
def search_orders_by_customer(keyword: str) -> list:
    """依客戶姓名關鍵字模糊查詢"""
    result = [o for o in orders if keyword in o["customer"]]
    if not result:
        return [{"error": f"找不到客戶名稱包含「{keyword}」的訂單"}]
    return result

if __name__ == "__main__":
    print("MCP Server 啟動中...")
    print("工具清單：")
    print("  - get_order_by_id: 依訂單編號查詢")
    print("  - search_orders_by_customer: 依客戶姓名查詢")
    mcp.run(transport="stdio")