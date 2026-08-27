"""The same agent loop, but built on LangChain instead of the raw API.

Keeping both implementations in the repo is a genuinely strong interview
signal: it shows you understand tool-calling from first principles AND can
work with a framework.

Run:  python agent_langchain.py "SELECT * FROM orders WHERE customer_id = 12345;"
"""

import sys

from dotenv import load_dotenv

from tools import get_schema, run_explain, safe_benchmark, create_index

load_dotenv()

from langchain.agents import AgentExecutor, create_tool_calling_agent  # noqa: E402
from langchain.tools import tool  # noqa: E402
from langchain_anthropic import ChatAnthropic  # noqa: E402
from langchain_core.prompts import ChatPromptTemplate  # noqa: E402

MODEL = "claude-sonnet-4-5"


# ---------------------------------------------------------------------------
# Wrap the same underlying functions as LangChain tools
# ---------------------------------------------------------------------------

@tool
def get_schema_tool() -> str:
    """Get the database schema: tables, columns, existing indexes, and row counts."""
    return get_schema()


@tool
def run_explain_tool(query: str) -> str:
    """Run EXPLAIN QUERY PLAN on a SELECT query and return the execution plan. Look for full table scans (SCAN TABLE)."""
    return run_explain(query)


@tool
def benchmark_tool(query: str, runs: int = 5) -> str:
    """Run a SELECT query several times and return the median execution time in ms. Use BEFORE and AFTER a fix."""
    return safe_benchmark(query, runs)


@tool
def create_index_tool(table: str, column: str) -> str:
    """Create an index on a COPY of the database (the original is never modified). Then benchmark the query on the copy."""
    return create_index(table, column)


def tune(user_query: str) -> str:
    """Run the LangChain agent loop and return the final report."""
    llm = ChatAnthropic(model=MODEL, temperature=0)

    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a senior SQL performance engineer. Diagnose the slow query, "
                "explain the bottleneck in plain English, apply a fix on the copy, and "
                "prove the speed-up with before/after benchmarks. Only run read-only "
                "queries and create indexes on the copy.\n\n"
                "FINAL SECTION — EVERY report MUST end with a section titled "
                "\"What I changed, explained simply\" written for a COMPLETE beginner "
                "who knows nothing about databases. It must contain:\n"
                "  1. WHAT was wrong — one or two sentences in everyday words.\n"
                "  2. WHAT I changed — show the ORIGINAL query and the NEW query side "
                "     by side (or exactly which index was added).\n"
                "  3. WHY it's faster — one or two sentences with a simple real-world "
                "     analogy (e.g. the index-at-the-back-of-a-book comparison).\n"
                "  4. A real-life comparison the reader can feel, e.g. before vs after "
                "     in everyday terms.\n"
                "Write it like you are explaining to a friend, never like a textbook.",
            ),
            ("human", "Optimize this slow query and prove the speed-up:\n{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ]
    )

    agent = create_tool_calling_agent(
        llm,
        [get_schema_tool, run_explain_tool, benchmark_tool, create_index_tool],
        prompt,
    )
    executor = AgentExecutor(agent=agent, tools=[
        get_schema_tool, run_explain_tool, benchmark_tool, create_index_tool
    ], verbose=True, max_iterations=8)

    result = executor.invoke({"input": user_query})
    return result["output"]


def main() -> None:
    if len(sys.argv) < 2:
        print('Usage: python agent_langchain.py "SELECT * FROM orders WHERE customer_id = 12345;"')
        sys.exit(1)
    query = " ".join(sys.argv[1:])
    print(tune(query))


if __name__ == "__main__":
    main()