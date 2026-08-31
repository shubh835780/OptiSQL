# LinkedIn Post — OptiSQL is now on the VS Code Marketplace

**Attach these 4 images to your post (LinkedIn shows up to 4 per post):**
1. [vscode-marketplace.png](https://raw.githubusercontent.com/shubh835780/OptiSQL/master/assets/vscode-marketplace.png) — OptiSQL Tuner in the VS Code Extensions search (the hook image)
2. [benchmark.png](https://raw.githubusercontent.com/shubh835780/OptiSQL/master/assets/benchmark.png)
3. [explain.png](https://raw.githubusercontent.com/shubh835780/OptiSQL/master/assets/explain.png)
4. [icon.png](https://raw.githubusercontent.com/shubh835780/OptiSQL/master/vscode-extension/assets/icon.png) (the ⚡ logo)

---

## Post body (copy below this line)

⚡ **My SQL-tuning AI agent is now on the VS Code Marketplace — install it in one click.**

I built an AI agent that finds slow SQL queries, fixes them, and *proves* the speed-up — all inside VS Code. No terminal, no pip, no setup. Install it, paste a slow query, done.

**Meet OptiSQL Tuner:**

🔍 **Diagnoses** — runs `EXPLAIN` to find full table scans & missing indexes
🛠️ **Fixes** — adds the index or rewrites the query, safely on a copy of the DB
📊 **Proves** — real before/after benchmarks (this one: 1,200 ms → 8 ms, ~99% faster)
🗣️ **Explains** — every fix in plain English, like a mentor showing their work

**Why this one's different:**
- **Safe by design** — it can never touch your real data. No DROP/DELETE/UPDATE. Ever.
- **Zero setup** — installs its own Python environment on first run
- **Works with GitHub Copilot too** — invoke it via `/optisql` or let the model call it as a tool

I built the whole thing from scratch — the tool-calling agent loop, the safe database layer, the integrity-signed build that detects tampering, and the full pipeline from GitHub → Marketplace.

**Try it free:**
🖥️ **VS Code Marketplace:** https://marketplace.visualstudio.com/items?itemName=shubh835780.optisql-tuner
🐙 **Open VSX (VSCodium/Linux):** https://open-vsx.org/extension/shubh835780/optisql-tuner
📦 **Source (MIT, open source):** https://github.com/shubh835780/OptiSQL

If you write SQL or build AI agents, I'd love your feedback — what should it tune next?

#SQL #AI #MachineLearning #Databases #OpenSource #Python #LLM #VSCODE #DeveloperTools #DataEngineering

---

## Drafting notes (delete before posting)

- Swap in your own before/after numbers if you record a fresh run.
- LinkedIn compresses PNGs; hero.png and icon.png are already optimized.
- Add a personal line or two if you like — recruiters remember people, not just projects.
- The `demo.gif` slot in the README is still a placeholder; a screen recording of the agent running would make this post pop.
