# 🛡️ Sentinel AI: Autonomous Supply Chain Risk Agent



> An enterprise-grade, stateful AI agent built with **LangGraph** that automates geopolitical, environmental, and financial risk assessments for global supply chains.
<img width="1110" height="581" alt="image" src="https://github.com/user-attachments/assets/7e2f4294-2bc8-4f96-bc12-87728b67cddd" />

<img width="1200" height="653" alt="final_image" src="https://github.com/user-attachments/assets/8aa5053d-09e4-4295-8570-870a11963dd5" />


## 📖 Overview
Manual vendor risk auditing is slow and relies on static data. **Sentinel AI** solves this by utilizing a multi-agent orchestration graph to autonomously investigate suppliers. 

When queried, the agent converts natural language to SQL to query an internal supplier database, retrieves the supplier's exact GPS coordinates and stock ticker, and dynamically chains real-time API calls (Weather, Finance, News) to generate a comprehensive, structured compliance report.

## ✨ Key Enterprise Features

*   **Multi-Agent Semantic Routing:** Utilizes a lightweight Llama 3.1 8B model to classify user intent (Chitchat vs. Audit vs. Unsafe), optimizing token costs and routing requests to the heavy Llama 3.1 70B reasoning engine only when necessary.
*   **Stateful Memory (SQLite Checkpointer):** Thread-level conversational memory allows users to ask contextual follow-up questions (e.g., *"Tell me more about the second supplier"*) without losing the graph's prior state or re-triggering expensive API calls.
*   **Dynamic Batch Processing:** Capable of handling queries that return multiple suppliers (e.g., *"Check all suppliers in China"*), forcing the LLM into an iterative loop to evaluate each entity individually before summarizing.
*   **Compliance Guardrails:** A dedicated formatting node enforces strict Output Guardrails, automatically structuring reports and **redacting sensitive PII/Internal Data** (like exact factory GPS coordinates) before presenting data to the UI.

## 🧠 Architecture Graph

<img width="601" height="357" alt="architecture_graph" src="https://github.com/user-attachments/assets/340fe854-ee94-461c-bde4-74a1670adc9b" />


1. **Gateway Router (8B):** Classifies prompt and routes to appropriate node.
2. **Core ReAct Agent (70B):** Reasons and executes tool calls sequentially.
3. **Tool Executor:** Interfaces with local DB and external APIs.
4. **Compliance Formatter (8B):** Enforces redaction and Markdown formatting.

## 🛠️ Tech Stack & APIs

*   **Orchestration Framework:** LangGraph (StateGraph, Checkpointers)
*   **LLM Provider:** NVIDIA NIM (Llama 3.1 70B Instruct & Llama 3.1 8B Instruct)
*   **Frontend UI:** Streamlit (Featuring streaming token generation and live tool-log sidebars)
*   **Database Tool:** SQLite3 (Simulated internal ERP/Supplier DB)
*   **Financial Data:** `yfinance` (Real-time stock market data)
*   **Environmental Data:** Open-Meteo API (Real-time extreme weather tracking)
*   **Geopolitical/News Data:** Tavily Search API (Optimized agentic web search)

