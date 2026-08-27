# ⚡ OptiSQL — SQL Performance-Tuning AI Agent

> **"OptiSQL is an AI agent that analyzes slow SQL queries, explains the bottleneck in plain English, recommends indexes or query rewrites, and proves the speed-up with before/after benchmarks — all on a realistic 1-million-row database."**

![Demo](assets/demo.gif)

> **Note:** `assets/demo.gif` is a placeholder — record a short screen capture of the agent running (Phase 7) and drop it here. The GIF at the top of the README is what makes recruiters stop scrolling.

---

## What it does

- **Analyzes slow SQL queries** against a realistic e-commerce database.
- **Diagnoses bottlenecks in plain English** — e.g. *"you're scanning all 1M rows because there's no index on `orders.customer_id`."*
- **Recommends and applies fixes** — usually a new index or a rewritten query — **on a copy of the database**.
- **Proves the improvement with real numbers**: before/after median timings.

### Example result

| Metric | Before | After | Speed-up |
|---|---|---|---|
| Query: `SELECT * FROM orders WHERE customer_id = 12345` | ~1,200 ms | ~8 ms | **99%** |

## How it works

```mermaid
flowchart TD
    U[You: a slow SQL query] --> A[Agent Brain: LLM]
    A -->|calls tools| T1[Tool: get_schema]
    A -->|calls tools| T2[Tool: run_explain]
    A -->|calls tools| T3[Tool: benchmark_query]
    A -->|calls tools| T4[Tool: create_index_on_copy]
    T1 --> DB[(Database: SQLite)]
    T2 --> DB
    T3 --> DB
    T4 --> DB
    A --> R[Report: diagnosis + fix + before/after timings]
```

The LLM can't touch the database directly. Instead it's given a small set of safe Python functions ("tools") it can call. It decides *which* tool to call and *when*; the Python code actually runs it and hands back the result. This tool-calling loop is the heart of every AI agent.

## Tech stack

- **Python 3.11+**
- **SQLite** (zero-setup database; MySQL optional via Docker)
- **Anthropic Claude** (via direct API **and** LangChain — two implementations)
- **Faker** (synthetic data)
- **Streamlit** (demo UI)

## Run it yourself

```bash
# 1. Clone & install
git clone <your-repo-url>
cd sql-tuning-agent
python -m venv venv
venv\Scripts\activate            # Windows
pip install -r requirements.txt

# 2. Add your API key
copy .env.example .env           # then edit .env with your ANTHROPIC_API_KEY

# 3. Generate the synthetic database (100k customers, 1M orders)
python make_data.py

# 4. Try the agent (CLI)
python agent.py "SELECT * FROM orders WHERE customer_id = 12345;"

# 5. Or launch the web demo
streamlit run app.py
```

**Two agent implementations, one repo:**
- `agent.py` — direct Anthropic Messages API, tool calling from first principles.
- `agent_langchain.py` — same agent on LangChain's `create_tool_calling_agent`.

```bash
# Run the tests
pytest tests/ -v
```

## Example slow queries to try

The schema deliberately omits several indexes. These queries will be slow — and each one the agent can fix:

```sql
-- Missing index on orders.customer_id (full table scan on 1M rows)
SELECT * FROM orders WHERE customer_id = 12345;

-- Missing index on orders.status
SELECT COUNT(*) FROM orders WHERE status = 'pending';

-- Missing index on orders.order_date (function-on-column kills index use)
SELECT * FROM orders WHERE order_date >= '2024-01-01';

-- Joins across orders and order_items without supporting indexes
SELECT c.name, SUM(oi.quantity) FROM customers c
JOIN orders o ON o.customer_id = c.id
JOIN order_items oi ON oi.order_id = o.id
WHERE c.country = 'US'
GROUP BY c.name;
```

## What I learned

*(This section is yours to write — reflection is what separates a project from a portfolio piece. Suggested notes: batch inserts for 1M rows, the median-vs-mean lesson in benchmarking, why EXPLAIN plans matter, and the tool-calling loop pattern.)*

## Project structure

```
sql-tuning-agent/
├── README.md            ← the star of the show
├── requirements.txt
├── .env.example         ← shows needed keys WITHOUT real values
├── .gitignore           ← never commit .env or *.db
├── make_data.py         ← generate synthetic data
├── db.py                ← safe read-only connection layer
├── tools.py             ← the agent's tools + guardrails
├── agent.py             ← direct API version
├── agent_langchain.py   ← framework version
├── app.py               ← Streamlit demo UI
├── tests/               ← pytest tests
└── assets/
    └── demo.gif         ← the agent in action
```

## Safety by design

- The database layer defaults to **read-only** — no DROP/DELETE/UPDATE/INSERT in the analysis path.
- `create_index` only ever modifies a **copy** (`shop_copy.db`); the original is untouched.
- A **max-iterations cap** stops the agent loop from running forever.
- API keys live in `.env` (gitignored) — never in committed code.

## Stretch goals

- [ ] MySQL & PostgreSQL support with per-engine EXPLAIN reading
- [ ] Natural-language input ("show me my slowest customers query") that generates SQL
- [ ] "Health check" mode scanning the whole DB for missing indexes
- [ ] LLM cost tracking
- [ ] Evaluation suite: known-bad queries with known-good fixes, scored by success rate

## License

MIT
