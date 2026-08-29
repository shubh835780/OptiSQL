# LinkedIn Post — OptiSQL

**Attach these 4 images to your post (LinkedIn shows up to 4 per post):**
1. [hero.png](https://raw.githubusercontent.com/shubh835780/OptiSQL/master/assets/hero.png)
2. [architecture.png](https://raw.githubusercontent.com/shubh835780/OptiSQL/master/assets/architecture.png)
3. [benchmark.png](https://raw.githubusercontent.com/shubh835780/OptiSQL/master/assets/benchmark.png)
4. [explain.png](https://raw.githubusercontent.com/shubh835780/OptiSQL/master/assets/explain.png)

---

## Post body (copy below this line)

⚡ **I built an AI agent that tunes slow SQL queries — and explains every fix in plain English.**

A single unindexed query on a 1-million-row database went from **1,200 ms to 8 ms — a 99% speed-up**. And it wasn't me who found the fix. It was an agent.

**Meet OptiSQL** — a SQL performance-tuning AI agent I built from scratch:

🔍 **Diagnoses** why a query is slow (EXPLAIN plans, missing indexes, full table scans)
🛠️ **Fixes** it — adds indexes or rewrites the query — safely, on a copy of the database
📊 **Proves** the improvement with real before/after benchmarks
🗣️ **Explains** what it changed in plain English — so a beginner can follow along too

I implemented it **two ways** to understand the difference:
1. Direct Anthropic API — tool-calling loop built from first principles
2. LangChain — same agent using `create_tool_calling_agent`

All against a **100% synthetic 1M-row e-commerce database** (no real customer data, fully reproducible).

**My favorite design decision:** the agent never touches the real database directly. It's given safe, read-only Python tools — it decides which to call, and guardrails keep it from ever running DROP/DELETE/UPDATE.

**What I learned:**
- A full table scan on 1M rows is *brutally* slow — and embarrassingly easy to fix
- Indexes are just the "index at the back of the book" — jump straight to the data
- Tool-calling loops are the heart of every useful AI agent
- Benchmarking properly (median, not mean) changes what you trust

🔗 **Repo (fully open source, MIT):** https://github.com/shubh835780/OptiSQL
🖥️ **Even better — try it as a VS Code extension** (also works with GitHub Copilot):
https://open-vsx.org/extension/shubh835780/optisql

If you work with SQL or AI agents, I'd love your thoughts — what would you add next?

#SQL #AI #MachineLearning #Databases #OpenSource #Python #LLM #DataEngineering

---

## Drafting notes (delete before posting)

- Replace the query example in slide 3 (`benchmark.png`) with your own run if you record one.
- Add your personal voice in one or two lines if you like — recruiters remember people, not just projects.
- The `demo.gif` slot in the README is still a placeholder; a screen recording of the agent running would make slide 2/3 pop.
