"""实拍走查：对着真实 uvicorn 逐帧核对两档显形时机。只通过 HTTP + 只读直查库。"""
from __future__ import annotations

import sqlite3
import sys
from datetime import datetime, timedelta, timezone

import httpx

BASE = "http://127.0.0.1:13500/api"
DB = "/tmp/live.db"
TS = "%Y-%m-%dT%H:%M:%SZ"
failures = []


def check(name: str, cond: bool, detail: str = ""):
    print(f"  [{'PASS' if cond else 'FAIL'}] {name} {detail}")
    if not cond:
        failures.append(name)


def backdate(key: str, minutes: int, project: int = 1) -> str:
    conn = sqlite3.connect(DB, timeout=30)
    row = conn.execute(
        "SELECT at FROM cache_entries WHERE key_digest=? AND project_id=?", (key, project)
    ).fetchone()
    new_at = (datetime.strptime(row[0], TS).replace(tzinfo=timezone.utc) - timedelta(minutes=minutes)).strftime(TS)
    conn.execute(
        "UPDATE cache_entries SET at=? WHERE key_digest=? AND project_id=?", (new_at, key, project)
    )
    conn.commit()
    conn.close()
    return new_at


def raw_state(key: str, at: str, project: int = 1):
    conn = sqlite3.connect(DB, timeout=30)
    r = conn.execute(
        "SELECT state FROM cache_entries WHERE project_id=? AND key_digest=? AND at=?",
        (project, key, at),
    ).fetchone()
    conn.close()
    return r[0] if r else None


c = httpx.Client(base_url=BASE, timeout=10)

print("== 0. 拨钟前抄底 ==")
pol = c.get("/策钉页").json()
print("  策钉:", pol)
check("种子默认懒判档", pol["expired_mode"] == "懒判")
snap0 = c.get("/缓存格?工程ID=1").json()
util0 = [e for e in snap0["列表"] if e["key_digest"] == "dig-util-02"][0]
print("  dig-util-02 写入时间/态:", util0["at"], util0["state"])
check("种子含 fresh-ttl 对照袋", "fresh-ttl" in snap0["有效集合"])
check("回包带 TTL分钟/超龄露面/有效集合",
      snap0["TTL分钟"] == pol["ttl_min"] and snap0["超龄露面"] == "懒判" and isinstance(snap0["有效集合"], list))

print("== 1. 夹具：dig-util-02 拨到 TTL 之外，态不动 ==")
old_at = backdate("dig-util-02", 120)
c.post("/策钉页", json={"TTL分钟": 30, "超龄露面": "懒判"})
print("  新 TTL=30 分钟，旧格写入时间:", old_at)

print("== 2. 懒判：命中前连续三帧旁读 ==")
for frame in (1, 2, 3):
    s = c.get("/缓存格?工程ID=1").json()
    rows = [e for e in s["列表"] if e["key_digest"] == "dig-util-02" and e["at"] == old_at]
    print(f"  帧{frame}: 旧格态={rows[0]['state']} 有效集合={s['有效集合']} TTL={s['TTL分钟']} 档={s['超龄露面']}")
    check(f"懒判帧{frame}旧格仍有效", rows[0]["state"] == "有效")
    check(f"懒判帧{frame}fresh袋在集合", "fresh-ttl" in s["有效集合"])

ev = c.get("/台账读?工程ID=1").json()["列表"]
kinds = {e["kind"] for e in ev}
check("懒判命中前台账无扫段迹", "扫段" not in kinds, str(kinds))
check("懒判命中前台账无超龄迹", "超龄" not in kinds)
v = c.get("/对照屏?工程ID=1").json()
check("对照屏 TTL/露面与策钉同数", v["TTL分钟"] == 30 and v["超龄露面"] == "懒判")

print("== 3. 懒判：命中判碰上才收口 ==")
h1 = c.post("/命中判", json={"工程ID": 1, "键摘要": "dig-util-02"}).json()
print("  第一次裁决:", h1)
check("裁决按未命中收口", h1["命中"] == "否" and "超龄未命中" in h1["说明"])
check("收口后旧格态=超龄(非作废)", raw_state("dig-util-02", old_at) == "超龄")
h2 = c.post("/命中判", json={"工程ID": 1, "键摘要": "dig-util-02"}).json()
print("  第二次裁决:", h2)
check("再判命中的是新落格", h2["命中"] == "是")
check("旧格永不再有效", raw_state("dig-util-02", old_at) == "超龄")
ev = c.get("/台账读?工程ID=1").json()["列表"]
check("懒判全程无扫段事件", not [e for e in ev if e["kind"] == "扫段"])
check("懒判留下超龄收口事件", any(e["kind"] == "超龄" for e in ev))

print("== 4. 换边先扫：同构夹具（dig-core-01 已超龄仍示有效）==")
core_at = backdate("dig-core-01", 120)
c.post("/策钉页", json={"超龄露面": "先扫"})
f1 = c.get("/缓存格?工程ID=1").json()
row1 = [e for e in f1["列表"] if e["key_digest"] == "dig-core-01" and e["at"] == core_at][0]
print("  命中前第一帧: 旧格态=", row1["state"], " 有效集合=", f1["有效集合"])
check("先扫第一帧旁读即移出有效集合", row1["state"] == "超龄" and "dig-core-01" not in f1["有效集合"])
check("先扫侧 fresh 袋仍在集合", "fresh-ttl" in f1["有效集合"])
f2 = c.get("/缓存格?工程ID=1").json()
check("连刷两帧不闪", f2["有效集合"] == f1["有效集合"])
ev1 = c.get("/台账读?工程ID=1").json()["列表"]
sweeps = [e for e in ev1 if e["kind"] == "扫段"]
check("台账有且仅有一条该格扫段迹", len(sweeps) == 1 and "dig-core-01" in sweeps[0]["detail"])
h3 = c.post("/命中判", json={"工程ID": 1, "键摘要": "dig-core-01"}).json()
print("  先扫下裁决:", h3)
check("命中判读到空位、措辞为无有效格", h3["命中"] == "否" and "无有效格" in h3["说明"])
check("先扫无裁决收口(超龄)事件", not [e for e in c.get('/台账读?工程ID=1').json()['列表'] if e['kind'] == '超龄' and 'dig-core-01' in e['detail']])

print("== 5. 工程隔离：乙的格不被甲的扫段误伤 ==")
edge_at = backdate("dig-edge-01", 120, project=2)
_ = c.get("/缓存格?工程ID=1").json()
check("旁读甲时乙的超龄格仍有效(直查库)", raw_state("dig-edge-01", edge_at, project=2) == "有效")
b = c.get("/缓存格?工程ID=2").json()
check("旁读乙才扫乙自己的", "dig-edge-01" not in b["有效集合"])
check("乙台账只有乙的扫段迹",
      all("dig-edge-01" in e["detail"] for e in c.get("/台账读?工程ID=2").json()["列表"] if e["kind"] == "扫段"))
a_sweeps = [e for e in c.get("/台账读?工程ID=1").json()["列表"] if e["kind"] == "扫段"]
check("甲台账扫段迹不含乙格", all("dig-edge-01" not in e["detail"] for e in a_sweeps))

print()
if failures:
    print(f"== 走查失败 {len(failures)} 项: {failures}")
    sys.exit(1)
print("== 走查全部通过 ==")
