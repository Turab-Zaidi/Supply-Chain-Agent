import streamlit as st
import time
from langchain_core.messages import HumanMessage
from src.agent.graph import app  # Your LangGraph app
import uuid

st.set_page_config(
    page_title="Sentinel AI | Supply Chain Risk",
    page_icon="🛡️",
    layout="wide"
)

st.markdown("""
    <style>
    .stChatMessage { border-radius: 10px; margin-bottom: 10px; }
    .st-emotion-cache-1c7n2ka { max-width: 950px; }
    </style>
""", unsafe_allow_html=True)

st.title("🛡️ Sentinel Supply Chain AI")
st.caption("Autonomous Risk Auditor | Powered by Llama 3.1 70B & LangGraph")

if "messages" not in st.session_state:
    st.session_state.messages = []
if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())

with st.sidebar:
    st.header("🛠️ Agent Thought Process")
    st.write("Real-time tool execution logs:")
    status_container = st.container()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

if prompt := st.chat_input("Ask about a supplier risk (e.g., 'Analyze TSMC's current risk')"):
    
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.sidebar:
            status_indicator = st.status("🚀 Sentinel is thinking...", expanded=True)

        config = {"configurable": {"thread_id": st.session_state.thread_id}}
        final_markdown_report = ""
        
        # --- LangGraph Stream Loop ---
        for event in app.stream({"messages": [HumanMessage(content=prompt)]}, config, stream_mode="updates"):
            
            if "tools" in event:
                tool_msgs = event["tools"]["messages"]
                for msg in tool_msgs:
                    status_indicator.write(f"✅ **Tool Executed:** {msg.name}")
                    with st.sidebar:
                        st.caption(f"Raw Output: {msg.content[:150]}...")

            if "compliance_formatter_node" in event:
                final_markdown_report = event["compliance_formatter_node"]["messages"][-1].content
                status_indicator.update(label="✨ Analysis Complete!", state="complete", expanded=False)

            elif "chitchat_node" in event:
                final_markdown_report = event["chitchat_node"]["messages"][-1].content
                status_indicator.update(label="💬 Assistant Responded", state="complete", expanded=False)

        def stream_data(text):
            for word in text.split(" "):
                yield word + " "
                time.sleep(0.04)

        if final_markdown_report:
            full_response = st.write_stream(stream_data(final_markdown_report))
            st.session_state.messages.append({"role": "assistant", "content": full_response})
        else:
            error_msg = "I encountered an error while processing the risk report. Please check the logs."
            st.error(error_msg)
            st.session_state.messages.append({"role": "assistant", "content": error_msg})