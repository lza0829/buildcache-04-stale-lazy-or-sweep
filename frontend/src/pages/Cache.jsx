import React, { useEffect, useState } from "react";
import { api } from "../api";

export default function Cache() {
  const [resp, setResp] = useState(null);
  const load = async () => setResp(await api.cache(1));
  useEffect(() => { load().catch(console.error); }, []);
  const list = resp?.列表 || [];
  return (
    <div>
      <h1>缓存格</h1>
      <p className="lead">有效 / 作废 / 驱逐 / 超龄条目与占用。旁读回包带策钉上下文，可逐帧核对有效集合。</p>
      <div className="row"><button className="secondary" onClick={load}>刷新（连刷两帧，有效标记不得无故闪掉）</button></div>
      {resp && (
        <div className="kpi">
          <div className="cell"><div className="n">{resp.TTL分钟}</div><div className="l">TTL分钟（与策钉页同一数）</div></div>
          <div className="cell"><div className="n">{resp.超龄露面}</div><div className="l">超龄露面档</div></div>
          <div className="cell"><div className="n">{(resp.有效集合 || []).length}</div><div className="l">有效集合条数</div></div>
          <div className="cell"><div className="n" style={{ fontSize: 15 }}>{(resp.有效集合 || []).join(", ") || "（空）"}</div><div className="l">有效集合成员</div></div>
        </div>
      )}
      <div className="panel">
        <table>
          <thead><tr><th>ID</th><th>键摘要</th><th>产物指纹</th><th>KB</th><th>命中次数</th><th>态</th><th>写入时间</th></tr></thead>
          <tbody>{list.map((x) => (<tr key={x.id}><td>{x.id}</td><td>{x.key_digest}</td><td>{x.artifact_fp}</td><td>{x.size_kb}</td><td>{x.hits}</td><td>{x.state}</td><td>{x.at}</td></tr>))}</tbody>
        </table>
      </div>
    </div>
  );
}
