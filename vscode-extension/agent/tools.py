"""The agent's tools: plain Python functions the LLM can call.

Each tool wraps the safe layer in db.py and adds two things the LLM
needs: a JSON schema (so it knows the arguments) and a guardrail (so it
can never mutate the real database). The LLM decides which tool to call
and when; this module actually executes it.

The pattern you see here -- describe a tool, the model requests it, your
code runs it and hands the result back -- is the heart of every AI agent.
"""

import re

from db import benchmark_query, create_index, get_schema, run_explain

# Queries the agent may NEVER run in the analysis path. Index creation is
# only allowed through create_index, which operates on a copy.
_FORBIDDEN = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|REPLACE|GRANT|REVOKE)\b",
    re.IGNORECASE,
)


# ---------------------------------------------------------------------------
# Tool implementations (thin wrappers over db.py with guardrails)
# ---------------------------------------------------------------------------

def safe_explain(query: str) -> str:
    """Guardrail: refuse dangerous statements before ever touching the DB."""
    if _FORBIDDEN.search(query):
        return ("Refused: EXPLAIN is read-only and will not run statements "
                "containing DROP, DELETE, UPDATE, INSERT, ALTER, or similar.")
    return run_explain(query)


def safe_benchmark(query: str, runs: int = 5) -> str:
    """Guardrail: benchmark only read-only queries."""
    if _FORBIDDEN.search(query):
        return ("Refused: benchmarking is read-only and will not run statements "
                "containing DROP, DELETE, UPDATE, INSERT, ALTER, or similar.")
    return benchmark_query(query, runs)


# ---------------------------------------------------------------------------
# Tool schemas (the LLM reads these to know what it can call)
# ---------------------------------------------------------------------------

TOOLS = [
    {
        "name": "get_schema",
        "description": "Get the database schema: tables, columns, existing indexes, and row counts.",
        "input_schema": {"type": "object", "properties": {}},
    },
    {
        "name": "run_explain",
        "description": "Run EXPLAIN QUERY PLAN on a SELECT query and return the execution plan. Use this to see why a query is slow (look for SCAN TABLE / full table scans).",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "The SELECT query to explain."}},
            "required": ["query"],
        },
    },
    {
        "name": "benchmark_query",
        "description": "Run a SELECT query several times and return the median execution time in milliseconds. Use this to measure a query BEFORE and AFTER an index or rewrite.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The SELECT query to benchmark."},
                "runs": {"type": "integer", "description": "Number of runs (default 5)."},
            },
            "required": ["query"],
        },
    },
    {
        "name": "create_index",
        "description": "Create an index on a COPY of the database. The original is never modified. After creating it, benchmark the same query on the copy to prove the speed-up.",
        "input_schema": {
            "type": "object",
            "properties": {
                "table": {"type": "string", "description": "Table name, e.g. 'orders'."},
                "column": {"type": "string", "description": "Column name, e.g. 'customer_id'."},
            },
            "required": ["table", "column"],
        },
    },
]


# ---------------------------------------------------------------------------
# Dispatch: map a tool name + args to a callable
# ---------------------------------------------------------------------------

def run_tool(name: str, args: dict) -> str:
    """Dispatch a tool request from the LLM to the right function."""
    if name == "get_schema":
        return get_schema()
    if name == "run_explain":
        return safe_explain(args["query"])
    if name == "benchmark_query":
        return safe_benchmark(args["query"], args.get("runs", 5))
    if name == "create_index":
        return create_index(args["table"], args["column"])
    return f"Unknown tool: {name}"