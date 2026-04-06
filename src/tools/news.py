from tavily import TavilyClient
from src.config import TAVILY_API_KEY

def search_supplier_news(query: str) -> str:
    """
    Searches the web for recent news about a supplier.
    Use this to find information on strikes, factory fires, lawsuits, or geopolitical tariffs.
    """
    try:
        client = TavilyClient(api_key=TAVILY_API_KEY)
        
        # Perform a search optimized for agents
        response = client.search(
            query=query, 
            search_depth="basic", 
            max_results=3
        )
        
        # Extract just the useful content to save LLM tokens
        results = []
        for result in response.get("results", []):
            results.append(f"Title: {result['title']}\nSummary: {result['content']}")
            
        return "\n\n".join(results) if results else "No significant news found."
    
    except Exception as e:
        return f"News search failed: {str(e)}"