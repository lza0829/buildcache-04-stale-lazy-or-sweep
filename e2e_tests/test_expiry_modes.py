"""超龄露面两档（懒判 / 先扫）验收测试。

被测：/workspace/backend 下的 FastAPI 应用（buildcache）。
夹具：把 dig-util-02 的写入时间拨到 TTL 之外、state 仍保持“有效”，
fresh-ttl 保持刚写入——看的是显形时机，不是改短 TTL 后旧成员离不离集合。
"""
from __future__ import annotations

import os
import tempfile

import pytest

# 必须在 import app.* 之前定库路径，config.py 在导入时读取环境变量
_TMP = tempfile.mkdtemp(prefix="buildcache-e2e-")
os.environ["BUILDCACHE_DB"] = os.path.join(_TMP, "test.db")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.config import DB_PATH  # noqa: E402
from app.db import db  # noqa: E402

PROJ_A = 1
PROJ_B = 2
OLD_KEY = "dig-util-02"
FRESH_KEY = "fresh-ttl"
TTL = 30  # 短而可核对的 TTL（分钟）


@pytest.fixture()
def client():
    """每个用例一个干净库：删文件后重新播种。"""
    for suffix in ("", "-wal", "-shm"):
        p = DB_PATH.with_name(DB_PATH.name + suffix)
        if p.exists():
            p.unlink()
    # 重新触发建表 + 播种
    from app.seed import seed_if_empty
    seed_if_empty()
    with TestClient(app) as c:
        yield c


# ---------- 夹具与读数助手 ----------

def backdate(key: str, minutes_ago: int, project_id: int = PROJ_A) -> str:
    """把指定格的写入时间往回拨，但 state 不动（墙钟已超龄、仍示有效）。"""
    from app.services.common import now
    from app.services.expiry import parse_ts
    from datetime import timedelta
    with db() as conn:
        row = conn.execute(
            "SELECT at FROM cache_entries WHERE key_digest=? AND project_id=?",
            (key, project_id),
        ).fetchone()
        new_at = (parse_ts(row["at"]) - timedelta(minutes=minutes_ago)).strftime(
            "%Y-%m-%dT%H:%M:%SZ"
        )
        conn.execute(
            "UPDATE cache_entries SET at=? WHERE key_digest=? AND project_id=?",
            (new_at, key, project_id),
        )
    return new_at


def snapshot_entry(client, key: str, project_id: int = PROJ_A):
    """抄有效成员、目标格的态和写入时间（只读缓存格旁读）。

    同键可能同时存在旧格与未命中落缓存的新格，因此 rows 全量返回，
    由用例按 at 区分“收口的旧格”和“新落的有效格”。
    """
    r = client.get(f"/api/缓存格?工程ID={project_id}").json()
    rows = [e for e in r["列表"] if e["key_digest"] == key]
    return {
        "rows": rows,
        "state": rows[0]["state"] if rows else None,
        "at": rows[0]["at"] if rows else None,
        "valid": list(r["有效集合"]),
        "ttl": r["TTL分钟"],
        "mode": r["超龄露面"],
    }


def row_state_by_at(project_id: int, key: str, at: str) -> str | None:
    """不经旁读边界，直接查库读某枚格的态（用于核对跨工程副作用）。"""
    with db() as conn:
        r = conn.execute(
            "SELECT state FROM cache_entries WHERE project_id=? AND key_digest=? AND at=?",
            (project_id, key, at),
        ).fetchone()
        return r["state"] if r else None


def set_mode(client, mode: str):
    r = client.post("/api/策钉页", json={"TTL分钟": TTL, "超龄露面": mode})
    assert r.status_code == 200
    pol = r.json()
    assert pol["ttl_min"] == TTL
    assert pol["expired_mode"] == mode
    return pol


def events(client, project_id: int = PROJ_A, kind: str | None = None):
    rows = client.get(f"/api/台账读?工程ID={project_id}").json()["列表"]
    return [x for x in rows if kind is None or x["kind"] == kind]


def event_kinds_before(client, project_id: int = PROJ_A):
    return {x["kind"] for x in events(client, project_id)}


# ---------- 懒判档 ----------

def test_lazy_expired_stays_valid_until_hit(client):
    set_mode(client, "懒判")
    old_at = backdate(OLD_KEY, 120)

    # 拨钟前抄写入时间和态
    before = snapshot_entry(client, OLD_KEY)
    assert before["state"] == "有效"
    assert before["at"] == old_at
    assert OLD_KEY in before["valid"]
    assert FRESH_KEY in before["valid"]  # 对照袋两档都留在有效集合

    # 命中前连续刷新三帧，格态不得被偷偷扫掉
    pre_kinds = event_kinds_before(client)
    for frame in range(3):
        snap = snapshot_entry(client, OLD_KEY)
        assert snap["state"] == "有效", f"懒判第{frame}帧被提前扫掉"
        assert OLD_KEY in snap["valid"]
        assert FRESH_KEY in snap["valid"]
    assert "扫段" not in event_kinds_before(client)  # 台账命中前无扫段迹
    assert "超龄" not in pre_kinds

    # 对照屏/总览这类巡检旁读也不得抢先改格态
    v = client.get("/api/对照屏?工程ID=1").json()
    assert v["超龄露面"] == "懒判" and v["TTL分钟"] == TTL
    assert OLD_KEY in snapshot_entry(client, OLD_KEY)["valid"]

    # 命中判碰上才按未命中收口
    r = client.post("/api/命中判", json={"工程ID": PROJ_A, "键摘要": OLD_KEY}).json()
    assert r["命中"] == "否"
    assert "超龄未命中" in r["说明"]

    after = snapshot_entry(client, OLD_KEY)
    # 旧格（原写入时间那枚）已收口为“超龄”，不是手工“作废”
    old_rows = [e for e in after["rows"] if e["at"] == old_at]
    assert len(old_rows) == 1 and old_rows[0]["state"] == "超龄"
    assert FRESH_KEY in after["valid"]
    # 未命中落缓存会补一枚同键新格，但旧格永不再以有效身份出现
    valid_for_key = [e for e in after["rows"] if e["state"] == "有效"]
    assert all(e["at"] != old_at for e in valid_for_key)

    # 收口之后不得再当有效命中：再判一次，命中的是新落的格，旧格仍是超龄
    r2 = client.post("/api/命中判", json={"工程ID": PROJ_A, "键摘要": OLD_KEY}).json()
    assert r2["命中"] == "是"
    assert row_state_by_at(PROJ_A, OLD_KEY, old_at) == "超龄"

    kinds = [x["kind"] for x in events(client)]
    assert "扫段" not in kinds               # 懒判全程没有扫段事件
    assert any(x["kind"] == "超龄" for x in events(client))


def test_lazy_fresh_bag_never_expired(client):
    set_mode(client, "懒判")
    backdate(OLD_KEY, 120)
    snap = snapshot_entry(client, FRESH_KEY)
    assert snap["state"] == "有效" and FRESH_KEY in snap["valid"]
    r = client.post("/api/命中判", json={"工程ID": PROJ_A, "键摘要": FRESH_KEY}).json()
    assert r["命中"] == "是"  # 未超龄，正常命中


# ---------- 先扫档 ----------

def test_eager_swept_before_any_hit(client):
    set_mode(client, "先扫")
    old_at = backdate(OLD_KEY, 120)

    # 任何人点命中判之前，第一帧旁读就须没有这枚有效格
    first = snapshot_entry(client, OLD_KEY)
    assert first["state"] == "超龄"
    assert OLD_KEY not in first["valid"]
    assert FRESH_KEY in first["valid"]       # 对照袋先扫侧也放过

    # 连刷两帧，有效标记不得无故闪掉（扫段幂等）
    second = snapshot_entry(client, OLD_KEY)
    assert second["valid"] == first["valid"]
    sweep_events = events(client, kind="扫段")
    assert len(sweep_events) == 1 and OLD_KEY in sweep_events[0]["detail"]

    # 命中判只是读到已经没有这枚有效格
    r = client.post("/api/命中判", json={"工程ID": PROJ_A, "键摘要": OLD_KEY}).json()
    assert r["命中"] == "否"
    assert "无有效格" in r["说明"]            # 不是懒判收口措辞
    assert not [x for x in events(client, kind="超龄")]  # 先扫没有裁决收口事件

    # 再判命中新落的格
    r2 = client.post("/api/命中判", json={"工程ID": PROJ_A, "键摘要": OLD_KEY}).json()
    assert r2["命中"] == "是"
    rows = client.get("/api/缓存格?工程ID=1").json()["列表"]
    assert [e for e in rows if e["at"] == old_at][0]["state"] == "超龄"


def test_eager_fresh_bag_survives_sweep(client):
    set_mode(client, "先扫")
    backdate(OLD_KEY, 120)
    snap = snapshot_entry(client, FRESH_KEY)
    assert snap["state"] == "有效" and FRESH_KEY in snap["valid"]
    # 扫完再看，fresh 依旧有效
    snap2 = snapshot_entry(client, FRESH_KEY)
    assert FRESH_KEY in snap2["valid"]
    r = client.post("/api/命中判", json={"工程ID": PROJ_A, "键摘要": FRESH_KEY}).json()
    assert r["命中"] == "是"


# ---------- 换边同构：同一夹具，显形必须反过来 ----------

@pytest.mark.parametrize("first_mode,second_mode", [("懒判", "先扫"), ("先扫", "懒判")])
def test_mode_swap_mirrors_visibility(client, first_mode, second_mode):
    old_at = backdate(OLD_KEY, 120)
    set_mode(client, first_mode)
    snap1 = snapshot_entry(client, OLD_KEY)
    present_first = OLD_KEY in snap1["valid"]
    assert present_first is (first_mode == "懒判")

    set_mode(client, second_mode)
    # 换边后用“已超龄仍示有效”的同构夹具再摆：结论必须反过来
    if second_mode == "懒判":
        # 先扫已把格置超龄：同构再摆 = 造一枚新的超龄仍有效格
        with db() as conn:
            conn.execute(
                "UPDATE cache_entries SET state='有效' WHERE key_digest=? AND project_id=?",
                (OLD_KEY, PROJ_A),
            )
    snap2 = snapshot_entry(client, OLD_KEY)
    present_second = OLD_KEY in snap2["valid"]
    assert present_second is (second_mode == "懒判")
    assert present_first != present_second
    # 拨了档但旁读结论不变即错：显式断言两帧相反
    assert old_at  # 夹具时间未动，动的只是露面档


def test_switching_projects_does_not_disturb_conclusion(client):
    """切到构工乙确认别的格没被扫，再切回甲，甲的结论还在。"""
    set_mode(client, "先扫")
    backdate(OLD_KEY, 120)
    snap_a = snapshot_entry(client, OLD_KEY)
    assert OLD_KEY not in snap_a["valid"]

    # 构工乙的格不得被甲这次扫段误伤
    snap_b = snapshot_b = client.get("/api/缓存格?工程ID=2").json()
    edge = [e for e in snap_b["列表"] if e["key_digest"] == "dig-edge-01"][0]
    assert edge["state"] == "有效"
    assert "dig-edge-01" in snap_b["有效集合"]
    # 乙工程台账没有甲的扫段迹
    assert not events(client, project_id=PROJ_B, kind="扫段")

    # 切回甲，显形结论还在；再来一轮已超龄仍示有效，显形不改口
    snap_a2 = snapshot_entry(client, OLD_KEY)
    assert snap_a2["valid"] == snap_a["valid"]
    assert OLD_KEY not in snap_a2["valid"]


# ---------- 半拖草稿 / 手工作废区分 / 半编途不介入 ----------

def test_half_drawn_ttl_is_draft_only(client):
    """滑杆拖一半就离开：分钟数和格态一起退回，半龄未落停在 TTL 未落定。

    前端草稿态由 Policy.jsx 保证（无保存动作即无请求）；后端侧验证：
    未发 POST 时 TTL 与格态都不变，且不存在部分写入。
    """
    pol_before = client.get("/api/策钉页").json()
    cache_before = client.get("/api/缓存格?工程ID=1").json()
    # 模拟“只在输入框改、没点保存”：不发起任何 POST
    pol_after = client.get("/api/策钉页").json()
    cache_after = client.get("/api/缓存格?工程ID=1").json()
    assert pol_after == pol_before
    assert [e["state"] for e in cache_after["列表"]] == [
        e["state"] for e in cache_before["列表"]
    ]


def test_manual_invalidate_is_distinct_from_sweep(client):
    """禁止用手点作废冒充扫段：手工走的是作废手，态=作废，无扫段事件。"""
    set_mode(client, "先扫")
    backdate(OLD_KEY, 120)
    _ = snapshot_entry(client, OLD_KEY)  # 先扫自然发生
    # 手工作废另一格
    r = client.post("/api/作废手", json={"工程ID": PROJ_A, "键摘要": "dig-core-01"}).json()
    assert r["结果"] == "完成"
    rows = client.get("/api/缓存格?工程ID=1").json()["列表"]
    manual = [e for e in rows if e["key_digest"] == "dig-core-01"][0]
    swept = [e for e in rows if e["key_digest"] == OLD_KEY][0]
    assert manual["state"] == "作废"
    assert swept["state"] == "超龄"
    ledger = events(client)
    assert any(x["kind"] == "作废" and "dig-core-01" in x["detail"] for x in ledger)
    assert any(x["kind"] == "扫段" and OLD_KEY in x["detail"] for x in ledger)


def test_half_build_not_involved_in_expiry(client):
    """半编途不收口超龄格：起半编不触发扫段/超龄事件。"""
    set_mode(client, "懒判")
    backdate(OLD_KEY, 120)
    client.post("/api/半编途/起", json={"工程ID": PROJ_A, "目标键": "dig-half-x"})
    assert "扫段" not in event_kinds_before(client)
    assert OLD_KEY in snapshot_entry(client, OLD_KEY)["valid"]


# ---------- 其它稳定性 ----------

def test_two_refreshes_no_flicker_lazy(client):
    set_mode(client, "懒判")
    backdate(OLD_KEY, 120)
    s1 = snapshot_entry(client, OLD_KEY)
    s2 = snapshot_entry(client, OLD_KEY)
    assert s1["valid"] == s2["valid"] and s1["state"] == s2["state"] == "有效"


def test_policy_ttl_matches_cache_side_read(client):
    pol = set_mode(client, "懒判")
    snap = snapshot_entry(client, OLD_KEY)
    assert snap["ttl"] == pol["ttl_min"] == TTL
    verify = client.get("/api/对照屏?工程ID=1").json()
    assert verify["TTL分钟"] == TTL


def test_rerun_same_fixture_same_conclusion(client):
    """隔一段时间再摆同夹具（同构复现），露面结论不改口。"""
    set_mode(client, "先扫")
    backdate(OLD_KEY, 120)
    first = OLD_KEY not in snapshot_entry(client, OLD_KEY)["valid"]
    # 再摆一轮：把格复位为超龄仍有效
    with db() as conn:
        conn.execute(
            "UPDATE cache_entries SET state='有效' WHERE key_digest=? AND project_id=?",
            (OLD_KEY, PROJ_A),
        )
    second = OLD_KEY not in snapshot_entry(client, OLD_KEY)["valid"]
    assert first is second is True


def test_sweep_is_scoped_per_project(client):
    set_mode(client, "先扫")
    old_at = backdate(OLD_KEY, 120)
    edge_at = backdate("dig-edge-01", 120, project_id=PROJ_B)
    _ = snapshot_entry(client, OLD_KEY)  # 只旁读甲，触发甲的扫段
    # 乙尚未被旁读：不经旁读边界直查库，乙的超龄格仍示有效（扫段不跨工程）
    assert row_state_by_at(PROJ_B, "dig-edge-01", edge_at) == "有效"
    # 甲的旧格已被扫、对照袋未受影响
    assert row_state_by_at(PROJ_A, OLD_KEY, old_at) == "超龄"
    assert FRESH_KEY in snapshot_entry(client, FRESH_KEY)["valid"]
    # 旁读乙才扫乙自己的
    client.get("/api/缓存格?工程ID=2")
    assert row_state_by_at(PROJ_B, "dig-edge-01", edge_at) == "超龄"
    # 乙的台账只有乙自己的扫段迹
    b_sweeps = events(client, project_id=PROJ_B, kind="扫段")
    assert b_sweeps and all("dig-edge-01" in x["detail"] for x in b_sweeps)
    # 甲台账的扫段迹不含乙的格
    a_sweeps = events(client, project_id=PROJ_A, kind="扫段")
    assert all("dig-edge-01" not in x["detail"] for x in a_sweeps)
