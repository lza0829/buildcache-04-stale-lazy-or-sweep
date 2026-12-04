import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Projects() {
  const [ov, setOv] = useState(null);
  const [mods, setMods] = useState([]);
  const [pid, setPid] = useState(1);
  const load = async () => {
    setOv(await api.overview(pid));
    setMods((await api.modules(pid)).列表 || []);
  };
  useEffect(() => { load().catch(console.error); }, [pid]);
  return (
    <div>
      <h1>工程册</h1>
      <p className="lead">登记工程与模块路径。构工甲 / 构工乙可切换旁读。</p>
      <div className="row">
        <label>工程ID<input type="number" value={pid} onChange={(e) => setPid(+e.target.value || 1)} /></label>
        <button onClick={load}>刷新</button>
      </div>
      {ov && (
        <div className="kpi">
          <div className="cell"><div className="n">{ov.有效条数}</div><div className="l">有效缓存</div></div>
          <div className="cell"><div className="n">{ov.占用KB}</div><div className="l">占用 KB</div></div>
          <div className="cell"><div className="n">{ov.工程?.name || "-"}</div><div className="l">当前工程</div></div>
          <div className="cell"><div className="n">{ov.策钉?.max_entries}</div><div className="l">上限条数</div></div>
        </div>
      )}
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>模块</th><th>路径</th></tr></thead>
          <tbody>{mods.map((m) => (<tr key={m.id}><td>{m.id}</td><td>{m.name}</td><td>{m.path}</td></tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
