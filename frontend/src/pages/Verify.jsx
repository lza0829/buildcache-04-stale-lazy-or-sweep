import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Verify() {
  const [v, setV] = useState(null);
  const [proj, setProj] = useState("深度正常可复用");
  const [msg, setMsg] = useState("");
  const load = async () => setV(await api.verify(1));
  useEffect(() => { load().catch(console.error); }, []);
  const save = async () => {
    const r = await api.setVerify({ 工程ID: 1, 投影: proj });
    setV(r);
    setMsg(JSON.stringify(r, null, 2));
  };
  return (
    <div>
      <h1>对照屏</h1>
      <p className="lead">投影文案与实测有效条数对照。</p>
      <div className="row">
        <label>投影文案<input value={proj} onChange={(e) => setProj(e.target.value)} style={{minWidth:280}} /></label>
        <button onClick={save}>写入投影</button>
        <button className="secondary" onClick={load}>刷新</button>
      </div>
      {v && (
        <div className="kpi">
          <div className="cell"><div className="n">{v.深度}</div><div className="l">实测深度</div></div>
          <div className="cell"><div className="n">{v.上限}</div><div className="l">上限</div></div>
          <div className="cell"><div className="n">{v.TTL分钟}</div><div className="l">TTL分钟</div></div>
          <div className="cell"><div className="n" style={{fontSize:16}}>{v.超龄露面}</div><div className="l">超龄露面</div></div>
          <div className="cell"><div className="n" style={{fontSize:16}}>{v.实测}</div><div className="l">实测摘要</div></div>
          <div className="cell"><div className="n" style={{fontSize:16}}>{v.投影?.projection || "-"}</div><div className="l">投影</div></div>
        </div>
      )}
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
