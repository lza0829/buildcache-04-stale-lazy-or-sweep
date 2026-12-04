import React, { useState } from "react";
import { api } from "../api";

export default function Fingerprint() {
  const [fp, setFp] = useState("fp-a11");
  const [msg, setMsg] = useState("");
  const go = async () => {
    const r = await api.fp({ 工程ID: 1, 指纹: fp });
    setMsg(JSON.stringify(r, null, 2));
  };
  return (
    <div>
      <h1>指纹核</h1>
      <p className="lead">产物指纹与缓存格是否一致。</p>
      <div className="row">
        <label>指纹<input value={fp} onChange={(e) => setFp(e.target.value)} /></label>
        <button onClick={go}>核对</button>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
