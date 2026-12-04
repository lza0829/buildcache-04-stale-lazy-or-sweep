import React, { useState } from "react";
import { api } from "../api";

export default function Hit() {
  const [key, setKey] = useState("dig-core-01");
  const [force, setForce] = useState(false);
  const [msg, setMsg] = useState("");
  const go = async () => {
    const r = await api.hit({ 工程ID: 1, 键摘要: key, 强制未命中: force });
    setMsg(JSON.stringify(r, null, 2));
  };
  return (
    <div>
      <h1>命中判</h1>
      <p className="lead">按键摘要裁决命中复用或未命中落格。</p>
      <div className="row">
        <label>键摘要<input value={key} onChange={(e) => setKey(e.target.value)} /></label>
        <label>强制未命中
          <select value={force ? "是" : "否"} onChange={(e) => setForce(e.target.value === "是")}>
            <option>否</option><option>是</option>
          </select>
        </label>
        <button onClick={go}>裁决</button>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
