import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Policy() {
  const [p, setP] = useState(null);
  // 草稿只活在本页内存：TTL滑杆拖一半就离开页面，分钟数和格态一起退回，
  // 半龄不落库、不落格。只有点“保存”才把整份草稿写进后端。
  const [draft, setDraft] = useState(null);
  const [msg, setMsg] = useState("");
  const load = async () => {
    const r = await api.policy();
    setP(r);
    setDraft({
      max_entries: r.max_entries,
      ttl_min: r.ttl_min,
      auto_invalidate: r.auto_invalidate,
      freeze: r.freeze,
      expired_mode: r.expired_mode,
    });
  };
  useEffect(() => { load().catch(console.error); }, []);
  const dirty = p && draft && (
    +draft.max_entries !== +p.max_entries ||
    +draft.ttl_min !== +p.ttl_min ||
    draft.auto_invalidate !== p.auto_invalidate ||
    draft.freeze !== p.freeze ||
    draft.expired_mode !== p.expired_mode
  );
  const save = async () => {
    const r = await api.setPolicy({
      上限条数: +draft.max_entries,
      TTL分钟: +draft.ttl_min,
      自动作废: draft.auto_invalidate,
      冻结: draft.freeze,
      超龄露面: draft.expired_mode,
    });
    setP(r);
    setDraft({
      max_entries: r.max_entries,
      ttl_min: r.ttl_min,
      auto_invalidate: r.auto_invalidate,
      freeze: r.freeze,
      expired_mode: r.expired_mode,
    });
    setMsg(JSON.stringify(r, null, 2));
  };
  const reset = () => {
    setDraft({
      max_entries: p.max_entries,
      ttl_min: p.ttl_min,
      auto_invalidate: p.auto_invalidate,
      freeze: p.freeze,
      expired_mode: p.expired_mode,
    });
    setMsg("已丢弃未保存草稿，分钟数和露面档回到已落库值。");
  };
  if (!p || !draft) return <div>加载中…</div>;
  return (
    <div>
      <h1>策钉页</h1>
      <p className="lead">
        缓存上限、TTL、自动作废与冻结。超龄露面是独立的一档：懒判=懒到命中判才收口，先扫=缓存格旁读先扫出有效集合。
        所有改动先留在本页草稿，点保存才落库；拖一半离开页面自动退回。
      </p>
      <div className="row">
        <label>上限条数
          <input type="number" value={draft.max_entries}
            onChange={(e) => setDraft({ ...draft, max_entries: e.target.value })} />
        </label>
        <label>TTL分钟（原有框，与露面档独立）
          <input type="number" value={draft.ttl_min}
            onChange={(e) => setDraft({ ...draft, ttl_min: e.target.value })} />
          <input type="range" min="1" max="240" value={draft.ttl_min}
            onChange={(e) => setDraft({ ...draft, ttl_min: e.target.value })}
            style={{ minWidth: 200 }} />
        </label>
        <label>超龄露面（新增档，种子里没有，默认懒判）
          <select value={draft.expired_mode}
            onChange={(e) => setDraft({ ...draft, expired_mode: e.target.value })}>
            <option value="懒判">懒判：裁决才破</option>
            <option value="先扫">先扫：旁读先扫出有效集合</option>
          </select>
        </label>
        <label>自动作废
          <select value={draft.auto_invalidate}
            onChange={(e) => setDraft({ ...draft, auto_invalidate: e.target.value })}>
            <option>是</option><option>否</option>
          </select>
        </label>
        <label>冻结
          <select value={draft.freeze}
            onChange={(e) => setDraft({ ...draft, freeze: e.target.value })}>
            <option>否</option><option>是</option>
          </select>
        </label>
        <button onClick={save}>保存</button>
        <button className="secondary" onClick={reset}>丢弃草稿</button>
      </div>
      <div className="row">
        <span className="lead" style={{ margin: 0 }}>
          {dirty ? "草稿有未落库改动（半龄状态，离开本页即退回）" : "草稿与已落库策钉一致"}
        </span>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
