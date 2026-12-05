"""老库迁移：policy 没有 expired_mode 列时启动补列，默认懒判；种子本身不含该档输入。"""
from __future__ import annotations

import os
import tempfile

import pytest

_tmp = tempfile.mkdtemp(prefix="buildcache-mig-")
os.environ["BUILDCACHE_DB"] = os.path.join(_tmp, "mig.db")

from app.config import DB_PATH  # noqa: E402
from app.db import db, init_schema, migrate  # noqa: E402


def test_migration_adds_expired_mode_default_lazy():
    # 手搓一个“老版本”库：policy 只有旧四列
    with db() as conn:
        init_schema(conn)
        conn.execute(
            "CREATE TABLE policy_old AS SELECT id, max_entries, ttl_min, auto_invalidate, freeze FROM policy"
        )
        conn.execute("DROP TABLE policy")
        conn.execute("ALTER TABLE policy_old RENAME TO policy")
        cols_before = {r["name"] for r in conn.execute("PRAGMA table_info(policy)")}
        assert "expired_mode" not in cols_before

    with db() as conn:
        migrate(conn)
        cols_after = {r["name"] for r in conn.execute("PRAGMA table_info(policy)")}
        assert "expired_mode" in cols_after
        row = conn.execute("SELECT expired_mode FROM policy WHERE id=1").fetchone()
        assert row["expired_mode"] == "懒判"

    # 再跑一次幂等不报错
    with db() as conn:
        migrate(conn)
    assert DB_PATH.exists()
