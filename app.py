"""Streamlit demo UI for OptiSQL — the SQL Performance-Tuning Agent.

Run:  streamlit run app.py

This turns the agent into a clickable web app. Users paste a slow SQL query,
click "Tune it", and get a structured report with before/after timings.
"""

import os

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

# Choose which backend to use
BACKEND = os.getenv("AGENT_BACKEND", "direct").lower()

if BACKEND == "langchain":
    from agent_langchain import tune
    backend_label = "LangChain"
else:
    from agent import tune
    backend_label = "Direct Anthropic API"

st.set_page_config(page_title="OptiSQL — SQL Performance-Tuning Agent", layout="centered")
st.title("⚡ OptiSQL — SQL Performance-Tuning Agent")
st.markdown(
    f"*Backend: {backend_label}  ·  Model: claude-sonnet-4-5*"
)

st.markdown(
    "Paste a slow SQL query below. The agent will:\n"
    "1. Read the database schema\n"
    "2. Run EXPLAIN to find the bottleneck\n"
    "3. Benchmark the query (before)\n"
    "4. Recommend and apply an index (on a copy)\n"
    "5. Benchmark again (after) and show you the speed-up\n"
)

query = st.text_area(
    "Slow SQL query",
    placeholder="SELECT * FROM orders WHERE customer_id = 12345;",
    height=120,
)

if st.button("Tune it", type="primary"):
    if not query.strip():
        st.warning("Please enter a SQL query.")
    else:
        with st.spinner("Agent is analyzing the query... (this may take a moment)"):
            try:
                result = tune(query.strip())
                st.markdown("## Results")
                st.markdown(result)
            except Exception as e:
                st.error(f"An error occurred: {e}")
                st.info("Make sure your ANTHROPIC_API_KEY is set in the .env file.")

st.markdown("---")
st.markdown(
    "**Tip:** Try queries that do lookups by `customer_id`, filter by `status`, "
    "or join across `orders` and `order_items` — these are deliberately unindexed."
)