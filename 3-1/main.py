from typing import List, Dict
from fastmcp import FastMCP

# ========== 建立 MCP Server ==========
mcp = FastMCP("KOKO Store")

# ========== 庫存資料 ==========
inventory: Dict[str, int] = {
    "咖啡": 42,
    "茶葉蛋": 18,
    "洋芋片": 30,
    "牛奶": 25
}

# ========== 定義 MCP 工具 ==========

@mcp.tool()
def search(query: str, limit: int = 10) -> List[Dict]:
    """依關鍵字搜尋商品並提供摘要
    
    Args:
        query: 搜尋關鍵字
        limit: 回傳上限（預設 10）
    
    Returns:
        搜尋結果陣列，格式為 [{"id", "title", "snippet"}]
    """
    results = []
    query = query.lower()
    
    for product, qty in inventory.items():
        if query in product.lower() and len(results) < limit:
            results.append({
                "id": product,
                "title": product,
                "snippet": f"{product} 庫存 {qty} 件"
            })
    
    return results


@mcp.tool()
def fetch(ids: List[str]) -> List[Dict]:
    """依 ID 取回商品完整庫存資訊
    
    Args:
        ids: 商品 ID 清單（字串陣列）
    
    Returns:
        商品詳細資訊陣列，格式為 [{"id", "text"}]
    """
    docs = []
    
    for _id in ids:
        if _id in inventory:
            docs.append({
                "id": _id,
                "text": f"{_id} 目前庫存 {inventory[_id]} 件"
            })
    
    return docs


# ========== 啟動服務 ==========
if __name__ == "__main__":
    # 使用 FastMCP 內建的 run 方法
    # 這會自動建立 FastAPI app 並啟動伺服器
    mcp.run(transport="sse")