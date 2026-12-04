import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Policy() {
  const [p, setP] = useState(null);
  const [msg, setMsg] = useState("");
  const load = async () => setP(await api.policy());
  useEffect(() => { load().catch(console.error); }, []);
  const save = async () => {
    const r = await api.setPolicy({
      上限条数: +p.max_entries,
      TTL分钟: +p.ttl_min,
      自动作废: p.auto_invalidate,
      冻结: p.freeze,
    });
    setP(r);
    setMsg(JSON.stringify(r, null, 2));
  };
  if (!p) return <div>加载中…</div>;
  return (
    <div>
      <h1>策钉页</h1>
      <p className="lead">缓存上限、TTL、自动作废与冻结。</p>
      <div className="row">
        <label>上限条数<input type="number" value={p.max_entries} onChange={(e) => setP({ ...p, max_entries: e.target.value })} /></label>
        <label>TTL分钟<input type="number" value={p.ttl_min} onChange={(e) => setP({ ...p, ttl_min: e.target.value })} /></label>
        <label>自动作废
          <select value={p.auto_invalidate} onChange={(e) => setP({ ...p, auto_invalidate: e.target.value })}>
            <option>是</option><option>否</option>
          </select>
        </label>
        <label>冻结
          <select value={p.freeze} onChange={(e) => setP({ ...p, freeze: e.target.value })}>
            <option>否</option><option>是</option>
          </select>
        </label>
        <button onClick={save}>保存</button>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
