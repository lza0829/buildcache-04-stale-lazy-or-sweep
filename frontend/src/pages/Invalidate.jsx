import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Invalidate() {
  const [list, setList] = useState([]);
  const [id, setId] = useState(1);
  const [msg, setMsg] = useState("");
  const load = async () => setList((await api.cache(1)).列表 || []);
  useEffect(() => { load().catch(console.error); }, []);
  const go = async () => {
    const r = await api.invalidate({ 工程ID: 1, 条目ID: id });
    setMsg(JSON.stringify(r, null, 2));
    await load();
  };
  return (
    <div>
      <h1>作废手</h1>
      <p className="lead">按条目 ID 作废有效缓存。</p>
      <div className="row">
        <label>条目ID<input type="number" value={id} onChange={(e) => setId(+e.target.value || 1)} /></label>
        <button onClick={go}>作废</button>
        <button className="secondary" onClick={load}>刷新</button>
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>键</th><th>态</th></tr></thead>
          <tbody>{list.map((x) => (<tr key={x.id}><td>{x.id}</td><td>{x.key_digest}</td><td>{x.state}</td></tr>))}</tbody>
        </table>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
