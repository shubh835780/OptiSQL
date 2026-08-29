"""Safe database connection layer.

Default mode is read-only. The agent never gets a connection that can
DROP, DELETE, UPDATE, or INSERT -- only SELECT and EXPLAIN. The single
write operation (create_index) operates on a COPY of the database so
the original is never modified.
"""

import os
import sqlite3
import shutil
import statistics
import time
from pathlib import Path


# Allow the host (e.g. the VS Code extension) to override where the database
# lives so the agent can run from an arbitrary working directory.
DB_PATH = Path(os.environ.get("OPTISQL_DB_PATH", "shop.db"))
COPY_PATH = Path(os.environ.get("OPTISQL_COPY_PATH", "shop_copy.db"))


def _connect(path: str | Path, read_only: bool = True) -> sqlite3.Connection:
    """Open a connection to the database.

    In read-only mode the connection can only run SELECT / EXPLAIN.
    Any write attempt will raise an sqlite3 error.
    """
    if read_only:
        uri = f"file:{path}?mode=ro"
        con = sqlite3.connect(uri, uri=True)
    else:
        con = sqlite3.connect(str(path))
    con.row_factory = sqlite3.Row
    return con


def get_schema() -> str:
    """Return CREATE TABLE statements and existing indexes as a string."""
    con = _connect(DB_PATH)
    cur = con.cursor()

    lines = []
    try:
        # Get table schemas
        cur.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name")
        tables = cur.fetchall()
        for t in tables:
            lines.append(f"-- Table: {t['name']}")
            lines.append(t["sql"] or "")
            lines.append("")

        # Get existing indexes
        cur.execute("SELECT name, sql FROM sqlite_master WHERE type='index' AND sql IS NOT NULL ORDER BY name")
        indexes = cur.fetchall()
        if indexes:
            lines.append("-- Existing indexes:")
            for idx in indexes:
                lines.append(f"  {idx['name']}: {idx['sql']}")
        else:
            lines.append("-- No user-defined indexes found.")

        # Row counts (so the LLM knows the scale)
        lines.append("-- Row counts:")
        for t in tables:
            cur.execute(f"SELECT COUNT(*) as cnt FROM [{t['name']}]")
            cnt = cur.fetchone()["cnt"]
            lines.append(f"  {t['name']}: {cnt:,} rows")
    finally:
        con.close()

    return "\n".join(lines)


def run_explain(query: str) -> str:
    """Run EXPLAIN QUERY PLAN on the given query and return the plan."""
    con = _connect(DB_PATH)
    cur = con.cursor()
    try:
        cur.execute(f"EXPLAIN QUERY PLAN {query}")
        rows = cur.fetchall()
        if not rows:
            return "No plan returned (query may be invalid or empty)."
        lines = ["QUERY PLAN:"]
        for r in rows:
            lines.append(f"  {r['detail']}")
        return "\n".join(lines)
    except Exception as e:
        return f"EXPLAIN failed: {e}"
    finally:
        con.close()


def benchmark_query(query: str, runs: int = 5) -> str:
    """Run the query several times and return the median execution time in ms."""
    con = _connect(DB_PATH)
    cur = con.cursor()
    timings: list[float] = []
    try:
        for _ in range(runs):
            start = time.perf_counter()
            cur.execute(query)
            # Fetch all results to ensure the full query actually runs
            cur.fetchall()
            elapsed = (time.perf_counter() - start) * 1000  # ms
            timings.append(elapsed)
        median = statistics.median(timings)
        return (
            f"Benchmark over {runs} runs:\n"
            f"  Median: {median:.2f} ms\n"
            f"  Min:    {min(timings):.2f} ms\n"
            f"  Max:    {max(timings):.2f} ms\n"
            f"  All:    {[f'{t:.2f}' for t in timings]}"
        )
    except Exception as e:
        return f"Benchmark failed: {e}"
    finally:
        con.close()


def create_index(table: str, column: str) -> str:
    """Create an index on a COPY of the database and return the result.

    The original is never modified. The copy is created fresh each time
    so repeated runs always start from the same baseline.
    """
    if not DB_PATH.exists():
        return f"Error: source database {DB_PATH} not found"

    # Copy the original database
    shutil.copy2(DB_PATH, COPY_PATH)
    index_name = f"idx_{table}_{column}"

    con = None
    try:
        con = _connect(COPY_PATH, read_only=False)
        cur = con.cursor()
        cur.execute(f"CREATE INDEX IF NOT EXISTS {index_name} ON {table} ({column})")
        con.commit()
        return (
            f"Index '{index_name}' created on {COPY_PATH.name}.\n"
            f"  Table: {table}, Column: {column}\n"
            f"  You can now benchmark against {COPY_PATH.name} to compare performance."
        )
    except Exception as e:
        return f"Failed to create index: {e}"
    finally:
        if con:
            con.close()