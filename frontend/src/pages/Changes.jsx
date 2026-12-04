import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Changes() {
  const [list, setList] = useState([]);
  const [path, setPath] = useState("src/core/a.c");
  const [digest, setDigest] = useState("dig-core-new");
  const [msg, setMsg] = useState("");
  const load = async () => setList((await api.changes(1)).列表 || []);
  useEffect(() => { load().catch(console.error); }, []);
  const submit = async () => {
    const r = await api.addChange({ 工程ID: 1, 路径: path, 摘要: digest });
    setMsg(JSON.stringify(r, null, 2));
    await load();
  };
  return (
    <div>
      <h1>变更加</h1>
      <p className="lead">源文件变更入队，供编译队与命中判使用。</p>
      <div className="row">
        <label>路径<input value={path} onChange={(e) => setPath(e.target.value)} /></label>
        <label>摘要<input value={digest} onChange={(e) => setDigest(e.target.value)} /></label>
        <button onClick={submit}>写入变更</button>
        <button className="secondary" onClick={load}>刷新</button>
      </div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>路径</th><th>摘要</th><th>态</th><th>时间</th></tr></thead>
          <tbody>{list.map((x) => (<tr key={x.id}><td>{x.id}</td><td>{x.path}</td><td>{x.digest}</td><td>{x.state}</td><td>{x.at}</td></tr>))}</tbody>
        </table>
      </div>
      {msg && <div className="msg">{msg}</div>}
    </div>
  );
}
