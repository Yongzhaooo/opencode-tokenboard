"""Generate deterministic test opencode.db with known sessions for golden tests."""
import sqlite3, json, os, time
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
NOW = datetime(2026, 5, 24, 12, 0, 0, tzinfo=CST)

SESSIONS = [
    # (agent, model_json, cost, in_tok, out_tok, cache_r, cache_w, mins_ago, title)
    ("Sisyphus - ultraworker",
     '{"id":"deepseek-v4-pro","providerID":"deepseek","variant":"medium"}',
     3.0302, 695931, 33641, 10224313, 59175, 60, "ultrawork: build token dashboard"),
    ("build",
     '{"id":"deepseek-v4-pro","providerID":"deepseek","variant":"medium"}',
     0.0282, 8806, 1240, 53376, 0, 120, "git operations"),
    ("explore",
     '{"id":"deepseek-v4-pro","providerID":"deepseek","variant":"default"}',
     0.2231, 93846, 2934, 318080, 0, 55, "explore opencode db schema"),
    ("explore",
     '{"id":"deepseek-v4-pro","providerID":"deepseek","variant":"default"}',
     0.1668, 62086, 9327, 176896, 0, 50, "explore sources directory"),
    ("general",
     '{"id":"deepseek-v4-pro","providerID":"deepseek","variant":"default"}',
     0.1562, 60732, 2101, 267008, 0, 45, "research context compression"),
    ("librarian",
     '{"id":"deepseek-v4-flash-free","providerID":"deepseek"}',
     0.0, 0, 0, 0, 0, 40, "search github for usage api"),
    ("explore",
     '{"id":"deepseek-v4-pro","providerID":"deepseek","variant":"default"}',
     0.1995, 56124, 9742, 455680, 0, 30, "explore myhermes repo"),
    ("explore",
     '{"id":"deepseek-v4-pro","providerID":"deepseek","variant":"default"}',
     0.1705, 66405, 7299, 188544, 0, 25, "explore automation tools"),
    ("Sisyphus - ultraworker",
     '{"id":"github-copilot/claude-opus-4.7","providerID":"github-copilot","variant":"max"}',
     0.0, 45000, 3200, 120000, 0, 15, "plan: review system design"),
    ("oracle",
     '{"id":"openai/gpt-5.5","providerID":"openai","variant":"high"}',
     0.0450, 15000, 1800, 30000, 0, 10, "oracle: architecture review"),
    ("Sisyphus - ultraworker",
     '{"id":"deepseek-v4-flash","providerID":"deepseek"}',
     0.0156, 12000, 800, 20000, 0, 5, "ulw: quick refactor"),
    ("build",
     '{"id":"github-copilot/gpt-5.5","providerID":"github-copilot"}',
     0.0, 8000, 400, 0, 0, 120, "plan agent invocation"),
    # Session from 2 days ago (for time range tests)
    ("explore",
     '{"id":"deepseek-v4-pro","providerID":"deepseek","variant":"default"}',
     0.5000, 200000, 10000, 500000, 25000, 2880, "old exploration session"),
]


def make_fixture_db(path):
    conn = sqlite3.connect(str(path))
    cur = conn.cursor()

    # Minimal opencode-compatible schema
    cur.execute("""CREATE TABLE IF NOT EXISTS session (
        id TEXT PRIMARY KEY,
        project_id TEXT,
        parent_id TEXT,
        slug TEXT,
        directory TEXT,
        title TEXT,
        agent TEXT,
        model TEXT,
        cost REAL,
        tokens_input INTEGER,
        tokens_output INTEGER,
        tokens_reasoning INTEGER,
        tokens_cache_read INTEGER,
        tokens_cache_write INTEGER,
        time_created INTEGER,
        time_updated INTEGER,
        time_compacting INTEGER
    )""")

    cur.execute("""CREATE TABLE IF NOT EXISTS message (
        id TEXT PRIMARY KEY,
        session_id TEXT,
        time_created INTEGER,
        time_updated INTEGER,
        data TEXT
    )""")

    for i, (agent, model_json, cost, in_tok, out_tok, cache_r, cache_w, mins_ago, title) in enumerate(SESSIONS):
        ts = NOW - timedelta(minutes=mins_ago)
        ts_unix = int(ts.timestamp())
        session_id = f"ses_fixture_{i:03d}"

        cur.execute("""INSERT INTO session VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (session_id, "proj_fixture", None, f"fix-{i}", "/fake/path",
             title, agent, model_json, cost, in_tok, out_tok, 0, cache_r, cache_w,
             ts_unix, ts_unix, 0))

        cur.execute("""INSERT INTO message VALUES (?,?,?,?,?)""",
            (f"msg_{i}_1", session_id, ts_unix, ts_unix,
             json.dumps({"role":"user","content":title})))

    conn.commit()
    conn.close()
    return path


def make_fixture_jsonc(path):
    data = {
        "provider": {
            "deepseek": {
                "models": {
                    "deepseek-v4-pro": {"cost":{"input":3,"output":6,"cache_read":0.025,"cache_write":0.025}},
                    "deepseek-v4-flash": {"cost":{"input":1,"output":2,"cache_read":0.02,"cache_write":0.02}},
                    "deepseek-v4-flash-free": {"cost":{"input":0,"output":0,"cache_read":0,"cache_write":0}},
                }
            },
            "openai": {
                "models": {
                    "gpt-5.5": {"cost":{"input":1.25,"output":10,"cache_read":0.625,"cache_write":1.25}},
                }
            }
        }
    }
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    return path


if __name__ == "__main__":
    fixtures_dir = os.path.dirname(os.path.abspath(__file__))
    make_fixture_db(os.path.join(fixtures_dir, "fixture.db"))
    make_fixture_jsonc(os.path.join(fixtures_dir, "fixture_opencode.jsonc"))
    print("Fixtures created: fixture.db, fixture_opencode.jsonc")
