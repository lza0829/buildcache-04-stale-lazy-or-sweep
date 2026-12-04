import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Arts() {
  const [list, setList] = useState([]);
  const load = async () => setList((await api.arts(1)).列表 || []);
  useEffect(() => { load().catch(console.error); }, []);
  return (
    <div>
      <h1>产物纹</h1>
      <p className="lead">编译产物名称与指纹。</p>
      <div className="row"><button className="secondary" onClick={load}>刷新</button></div>
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>名称</th><th>指纹</th><th>KB</th><th>任务</th></tr></thead>
          <tbody>{list.map((x) => (<tr key={x.id}><td>{x.id}</td><td>{x.name}</td><td>{x.fingerprint}</td><td>{x.size_kb}</td><td>{x.job_id || "-"}</td></tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
