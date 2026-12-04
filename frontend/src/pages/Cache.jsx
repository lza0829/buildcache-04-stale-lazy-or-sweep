import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Cache() {
  const [list, setList] = useState([]);
  const load = async () => setList((await api.cache(1)).列表 || []);
  useEffect(() => { load().catch(console.error); }, []);
  return (
    <div>
      <h1>缓存格</h1>
      <p className="lead">有效 / 作废 / 驱逐条目与占用。</p>
      <div className="row"><button className="secondary" onClick={load}>刷新</button></div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>键摘要</th><th>产物指纹</th><th>KB</th><th>命中次数</th><th>态</th></tr></thead>
          <tbody>{list.map((x) => (<tr key={x.id}><td>{x.id}</td><td>{x.key_digest}</td><td>{x.artifact_fp}</td><td>{x.size_kb}</td><td>{x.hits}</td><td>{x.state}</td></tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
