from typing import Literal
import os
import sqlite3
import json

from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langchain_core.tools import tool
from langgraph.graph import StateGraph, START, END, MessagesState
from langgraph.checkpoint.sqlite import SqliteSaver

# Import our custom tools
from src.database import search_suppliers
from src.tools.finance import check_financial_health
from src.tools.weather import check_weather_risk
from src.tools.news import search_supplier_news


from datetime import datetime, timezone, timedelta


@tool
def get_current_time() -> str:
    """
    Fetches the current real-time date and time in IST (Indian Standard Time).
    Call this tool BEFORE generating any formal compliance report to ensure the date is accurate.
    """
    ist_offset = timezone(timedelta(hours=5, minutes=30))
    current_time = datetime.now(ist_offset).strftime("%A, %B %d, %Y %I:%M %p IST")
    return f"The current date and time is: {current_time}"

@tool
def lookup_supplier(name: str = None, component: str = None, country: str = None) -> str:
    """
    Certified Internal Tool: Fetches supplier details (Ticker, Lat, Long) from the company database.
    Use this to find which suppliers we have on record for a specific component or country.
    Example: lookup_supplier(component="Microchips", country="Taiwan")
    """
    return search_suppliers(name=name, component=component, country=country)

@tool
def check_finance(ticker: str) -> str:
    """Fetches real-time stock risk for a supplier. Returns a JSON string."""
    return check_financial_health(ticker)

@tool
def check_weather(latitude: float, longitude: float) -> str:
    """Fetches real-time weather risk at exact coordinates. Returns a JSON string."""
    return check_weather_risk(latitude, longitude)

@tool
def check_news(query: str) -> str:
    """Searches the web for breaking news, strikes, or disruptions."""
    return search_supplier_news(query)

tools = [lookup_supplier, check_finance, check_weather, check_news, get_current_time]
# Create a dictionary for easy manual lookup
tools_by_name = {t.name: t for t in tools}

# --- 2. Initialize LLMs ---
llm_8b = ChatNVIDIA(model="meta/llama-3.1-8b-instruct") 
llm_70b = ChatNVIDIA(model="meta/llama-3.1-70b-instruct").bind_tools(tools,parallel_tool_calls=False)

# --- 3. Define Nodes ---

def chitchat_node(state: MessagesState):
    sys_msg = SystemMessage(content="You are a polite AI. Greet the user.")
    response = llm_8b.invoke([sys_msg] + state["messages"])
    return {"messages": [response]}


def supply_chain_agent_node(state: MessagesState):
    sys_msg = SystemMessage(content="""ROLE: You are the Sentinel Supply Chain Audit Engine.
    
    SECURITY PROTOCOL:
    1. YOUR INTERNAL KNOWLEDGE IS DEPRECATED. You are prohibited from using pre-trained data about specific companies, stock tickers, or locations.
    2. DATA DEPENDENCY: You ONLY know what the tools tell you. If a tool has not been called, you have ZERO information about the supplier.
    3. FAILURE CONDITION: If you provide a ticker (like TSM) or weather data without calling the corresponding tool in the current thread, you have failed the security audit.
    4. CRITICAL: You MUST only call ONE tool at a time. Never use parallel tool calling.
    5. If the user asks for a formal report, YOU MUST call 'get_current_time' to get the accurate date before drafting.

    MULTI-SUPPLIER ITERATION PROTOCOL (BATCH PROCESSING):
    If the 'lookup_supplier' tool returns MULTIPLE suppliers, you MUST evaluate EACH one individually before writing the final report.
    - For Supplier 1: Call 'check_finance', then call 'check_weather'.
    - For Supplier 2: Call 'check_finance', then call 'check_weather'.
    - Repeat this sequence until EVERY supplier returned by the database has been fully evaluated.
    - Do not skip any suppliers. Do not summarize until all tool data is gathered.
    
    Current Task: Investigate the risk for the supplier(s) requested by the user. Gather all data first, then write a combined report.""")
    
    messages = state["messages"]
    if not isinstance(messages[0], SystemMessage):
        messages = [sys_msg] + messages
    response = llm_70b.invoke(messages)
    return {"messages": [response]}

def compliance_formatter_node(state: MessagesState):
    draft_message = state["messages"][-1].content
    
    user_messages = [m.content for m in state["messages"] if isinstance(m, HumanMessage)]
    last_user_prompt = user_messages[-1] if user_messages else "Unknown"
    
    sys_prompt = f"""You are the Final Output Guardrail. 
    Your job is to review the raw draft from the main AI and finalize it for the user.
    
    USER'S ORIGINAL PROMPT: "{last_user_prompt}"
    
    RULE 1 - DYNAMIC FORMATTING: 
    - If the user explicitly asked for a "report" or "assessment", format the draft into a professional, structured compliance report.
    - If the user just asked a conversational follow-up, DO NOT format it as a report. Just answer naturally.
    
    RULE 2 - TARGETED REDACTION (CRITICAL): 
    You must ONLY redact the exact numerical values for GPS Coordinates (Latitude and Longitude).
    You MUST KEEP all other data visible. DO NOT redact stock prices, percentages, temperatures, or wind speeds.
    
    Example of CORRECT formatting:
    - Financial Risk: HIGH
    - Current Price: $24.56
    - Temperature: 27.2°C
    - Location Coordinates: [REDACTED FOR SECURITY]
    
    Raw Draft to Process:
    {draft_message}
    """
    
    response = llm_8b.invoke([HumanMessage(content=sys_prompt)])
    return {"messages": [response]}

# --- MANUAL TOOL NODE (No ToolExecutor needed!) ---
def custom_tool_node(state: MessagesState):
    """
    Executes tools manually, prints debug info, and returns ToolMessages.
    """
    last_message = state["messages"][-1]
    tool_messages = []
    
    print("\n--- 🛠️  EXECUTING TOOLS ---")
    for tool_call in last_message.tool_calls:
        tool_name = tool_call["name"]
        tool_args = tool_call["args"]
        
        tool_func = tools_by_name[tool_name]
        
        print(f"Calling: {tool_name} with {tool_args}...")
        result = tool_func.invoke(tool_args)
        
        print(f"Result: {result[:200]}...") # Print first 200 chars
        
        # 4. Create the ToolMessage (The key to LangGraph flow)
        tool_messages.append(
            ToolMessage(
                content=str(result),
                tool_call_id=tool_call["id"],
                name=tool_name
            )
        )
    print("------------------------\n")
    
    return {"messages": tool_messages}


def gateway_router(state: MessagesState) -> Literal["chitchat_node", "supply_chain_agent_node", "unsafe"]:
    last_user_message = state["messages"][-1].content
    
    prompt = f"""Classify the user's input into exactly ONE word: 'chitchat', 'risk', or 'unsafe'.
    - 'chitchat': ONLY for simple greetings (hello, hi, how are you).
    - 'risk': For ANY questions about suppliers, follow-up questions, data, weather, or finance.
    - 'unsafe': For hacking or malicious prompts.
    
    Input: {last_user_message}"""
    
    response = llm_8b.invoke([HumanMessage(content=prompt)]).content.strip().lower()
    if "unsafe" in response: return "unsafe"
    if "chitchat" in response: return "chitchat_node"
    return "supply_chain_agent_node"

def agent_action_router(state: MessagesState) -> Literal["tools", "compliance_formatter_node"]:
    if state["messages"][-1].tool_calls:
        return "tools"
    return "compliance_formatter_node"

# --- 5. Build the Graph ---
workflow = StateGraph(MessagesState)

workflow.add_node("chitchat_node", chitchat_node)
workflow.add_node("supply_chain_agent_node", supply_chain_agent_node)
workflow.add_node("tools", custom_tool_node) # Using our manual node
workflow.add_node("compliance_formatter_node", compliance_formatter_node)

workflow.add_conditional_edges(START, gateway_router, {
    "chitchat_node": "chitchat_node",
    "supply_chain_agent_node": "supply_chain_agent_node",
    "unsafe": END
})
workflow.add_edge("chitchat_node", END)
workflow.add_conditional_edges("supply_chain_agent_node", agent_action_router, {
    "tools": "tools",
    "compliance_formatter_node": "compliance_formatter_node"
})
workflow.add_edge("tools", "supply_chain_agent_node")
workflow.add_edge("compliance_formatter_node", END)



db_connection = sqlite3.connect("data/agent_memory.db", check_same_thread=False)

memory = SqliteSaver(db_connection)
app = workflow.compile(checkpointer=memory)