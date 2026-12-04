import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Half() {
  const [list, setList] = useState([]);
  const [target, setTarget] = useState("dig-half-01");
  const [hid, setHid] = useState(1);
  const [msg, setMsg] = useState("");
  const load = async () => setList((await api.half(1)).列表 || []);
  useEffect(() => { load().catch(console.error); }, []);
  const start = async () => {
    const r = await api.halfStart({ 工程ID: 1, 目标键: target });
    setMsg(JSON.stringify(r, null, 2));
    if (r.半编ID) setHid(r.半编ID);
    await load();
  };
  const finish = async (ok) => {
    const r = await api.halfFinish({ 半编ID: hid, 成功: ok });
    setMsg(JSON.stringify(r, null, 2));
    await load();
  };
  return (
    <div>
      <h1>半编途</h1>
      <p className="lead">半截编译在途：起半编、成功收口或失败回退。</p>
      <div className="row">
        <label>目标键<input value={target} onChange={(e) => setTarget(e.target.value)} /></label>
        <button onClick={start}>起半编</button>
        <label>半编ID<input type="number" value={hid} onChange={(e) => setHid(+e.target.value || 1)} /></label>
        <button onClick={() => finish(true)}>收口成功</button>
        <button className="secondary" onClick={() => finish(false)}>收口失败</button>
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>目标</th><th>态</th><th>策钉快照</th></tr></thead>
          <tbody>{list.map((x) => (<tr key={x.id}><td>{x.id}</td><td>{x.target}</td><td>{x.state}</td><td>{x.policy_snap}</td></tr>))}</tbody>
        </table>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
