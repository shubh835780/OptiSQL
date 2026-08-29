"""The agent loop: direct Anthropic Messages API with tool calling.

This is the "AI" part. The loop is:

    1. Send the user's request + the list of available tools.
    2. The LLM replies either with a final answer, or a request to call a tool.
    3. If it asks for a tool, run it and feed the result back.
    4. Repeat until the LLM gives its final diagnosis + recommendation.

It's deliberately framework-free so you can see exactly what is happening.
agent_langchain.py does the same thing on top of LangChain.

Run:  python agent.py "SELECT * FROM orders WHERE customer_id = 12345;"
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv

from tools import TOOLS, run_tool

load_dotenv()

import anthropic  # noqa: E402  (after load_dotenv so .env is available)

MODEL = "claude-sonnet-4-5"
MAX_ITERATIONS = 8  # guardrail: the loop can never run forever

SYSTEM_PROMPT = (
    "You are a senior SQL performance engineer. You are given a slow SQL query "
    "and a synthetic e-commerce database. Use the available tools to diagnose "
    "the bottleneck and recommend a fix. Always:\n"
    "1. Look at the schema (get_schema) to understand the tables and existing indexes.\n"
    "2. Run EXPLAIN (run_explain) on the query to find full table scans.\n"
    "3. Benchmark the query (benchmark_query) to get a before number.\n"
    "4. Recommend and apply a fix on the copy (create_index), then benchmark again "
    "   on the copy to prove the improvement.\n"
    "Finish with a clear report: diagnosis in plain English, the fix, and "
    "before/after timings. You may only run read-only queries (SELECT) and "
    "create indexes on the copy -- never DROP, DELETE, UPDATE, INSERT, or ALTER.\n\n"
    "FINAL SECTION — EVERY report MUST end with a section titled "
    "\"What I changed, explained simply\" written for a COMPLETE beginner who "
    "knows nothing about databases. It must contain:\n"
    "  1. WHAT was wrong — one or two sentences in everyday words (no jargon, "
    "     e.g. 'The database had to check every single order to find yours.').\n"
    "  2. WHAT I changed — show the ORIGINAL query and the NEW query side by side "
    "     (or exactly which index was added, e.g. 'Added an index on orders.customer_id').\n"
    "  3. WHY it's faster — one or two sentences using a simple real-world analogy "
    "     (e.g. 'An index is like the index at the back of a book: you jump straight "
    "     to the page instead of reading every page.').\n"
    "  4. A real-life comparison the reader can feel, e.g. 'Before it took about the "
    "     time to blink twice; now it's faster than a click.'\n"
    "Write it like you are explaining to a friend, never like a textbook."
)


def tune(user_query: str, max_iterations: int = MAX_ITERATIONS) -> str:
    """Run the agent loop and return the final report."""
    client = anthropic.Anthropic()
    messages = [
        {
            "role": "user",
            "content": f"Optimize this slow query and prove the speed-up:\n{user_query}",
        }
    ]

    for _ in range(max_iterations):
        response = client.messages.create(
            model=MODEL,
            max_tokens=1500,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )

        if response.stop_reason != "tool_use":
            # Final answer
            text = "".join(
                block.text for block in response.content if hasattr(block, "text")
            )
            return text.strip() or "(The model returned an empty report.)"

        # The model wants to call one or more tools: run them and feed results back.
        messages.append({"role": "assistant", "content": response.content})

        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                result = run_tool(block.name, block.input)
                print(f"\n[agent] tool '{block.name}' -> {str(result)[:200]}...", file=sys.stderr)
                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": str(result),
                    }
                )
        messages.append({"role": "user", "content": tool_results})

    return "Reached the maximum number of iterations. Here is the partial report: " + messages[-1]["content"][0]["content"]


def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: python agent.py \"SELECT * FROM orders WHERE customer_id = 12345;\"")
        sys.exit(1)
    query = " ".join(sys.argv[1:])
    print(tune(query))


if __name__ == "__main__":
    main()