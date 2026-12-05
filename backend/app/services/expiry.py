"""超龄判定与扫段（sweep）领域服务。

时钟统一取自 app.services.common.now()，判定为纯函数、可注入当前时刻，
触发点（缓存格旁读 / 命中判）由调用方按策钉档决定，本模块不内置后台巡检。
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.services.common import now, rows

MODE_LAZY = "懒判"      # 懒到裁决才破
MODE_EAGER = "先扫"     # 先扫出有效集合
MODES = (MODE_LAZY, MODE_EAGER)

STATE_EXPIRED = "超龄"  # TTL 超龄扫出/裁决收口，区别于手工“作废”与容量“驱逐”

_TS_FMT = "%Y-%m-%dT%H:%M:%SZ"


def parse_ts(text: str) -> datetime:
    return datetime.strptime(text, _TS_FMT).replace(tzinfo=timezone.utc)


def is_expired(at_text: str, ttl_min: int, now_dt: datetime | None = None) -> bool:
    """墙钟已越过写入时间 + TTL 才算超龄；恰好到界不算。"""
    if now_dt is None:
        now_dt = parse_ts(now())
    age = now_dt - parse_ts(at_text)
    return age > timedelta(minutes=int(ttl_min))


def find_expired(conn, project_id: int, ttl_min: int) -> list[dict]:
    """找出该工程下 state='有效' 但墙钟已超龄的格（只读，不改态）。"""
    candidates = rows(
        conn.execute(
            "SELECT * FROM cache_entries WHERE project_id=? AND state='有效' ORDER BY id",
            (project_id,),
        ).fetchall()
    )
    return [e for e in candidates if is_expired(e["at"], ttl_min)]


def sweep_project(conn, project_id: int, ttl_min: int) -> list[dict]:
    """把指定工程的超龄有效格扫出有效集合，并在台账留下扫段迹。

    仅作用于当前工程，其它工程的格不会被误伤；幂等：没有超龄格时不写事件。
    """
    victims = find_expired(conn, project_id, ttl_min)
    stamp = now()
    for e in victims:
        conn.execute(
            "UPDATE cache_entries SET state=? WHERE id=? AND state='有效'",
            (STATE_EXPIRED, e["id"]),
        )
        conn.execute(
            "INSERT INTO events(project_id, kind, detail, at) VALUES (?,?,?,?)",
            (
                project_id,
                "扫段",
                f"超龄扫出 {e['key_digest']}(id={e['id']}) ttl={ttl_min}分钟",
                stamp,
            ),
        )
    return victims
