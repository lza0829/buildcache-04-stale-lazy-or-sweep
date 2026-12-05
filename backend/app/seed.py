from __future__ import annotations
from datetime import datetime, timezone
from app.db import db, init_schema, migrate


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def seed_if_empty() -> None:
    with db() as conn:
        init_schema(conn)
        migrate(conn)
        n = conn.execute("SELECT COUNT(*) AS c FROM projects").fetchone()["c"]
        if n:
            return
        t = now()
        conn.execute("INSERT INTO projects(id, name, active) VALUES (1, '构工甲', '是')")
        conn.execute("INSERT INTO projects(id, name, active) VALUES (2, '构工乙', '是')")
        conn.executemany(
            "INSERT INTO modules(id, project_id, name, path) VALUES (?,?,?,?)",
            [
                (1, 1, "核心库", "src/core"),
                (2, 1, "工具层", "src/util"),
                (3, 2, "边缘包", "pkg/edge"),
            ],
        )
        conn.execute(
            "INSERT INTO policy(id, max_entries, ttl_min, auto_invalidate, freeze, expired_mode) "
            "VALUES (1, 8, 60, '是', '否', '懒判')"
        )
        conn.executemany(
            "INSERT INTO cache_entries(id, project_id, key_digest, artifact_fp, size_kb, hits, state, at) VALUES (?,?,?,?,?,?,?,?)",
            [
                (1, 1, "dig-core-01", "fp-a11", 420, 3, "有效", t),
                (2, 1, "dig-util-02", "fp-b22", 180, 1, "有效", t),
                (3, 2, "dig-edge-01", "fp-c33", 260, 0, "有效", t),
                (4, 1, "fresh-ttl", "fp-d44", 96, 0, "有效", t),
            ],
        )
        conn.executemany(
            "INSERT INTO artifacts(id, project_id, job_id, name, fingerprint, size_kb, at) VALUES (?,?,?,?,?,?,?)",
            [
                (1, 1, None, "core.o", "fp-a11", 420, t),
                (2, 1, None, "util.o", "fp-b22", 180, t),
                (3, 2, None, "edge.o", "fp-c33", 260, t),
                (4, 1, None, "fresh.o", "fp-d44", 96, t),
            ],
        )
        conn.execute(
            "INSERT INTO verify_proj(id, project_id, kind, projection, at) VALUES (1, 1, '缓存深度', '深度正常可复用', ?)",
            (t,),
        )
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (1, '种子', '初始缓存四格（含 fresh-ttl 对照袋）', ?)",
            (t,),
        )
