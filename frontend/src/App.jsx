import React from "react";
import { NavLink, Route, Routes } from "react-router-dom";
import Projects from "./pages/Projects";
import Changes from "./pages/Changes";
import Jobs from "./pages/Jobs";
import Cache from "./pages/Cache";
import Hit from "./pages/Hit";
import Invalidate from "./pages/Invalidate";
import Arts from "./pages/Arts";
import Half from "./pages/Half";
import Policy from "./pages/Policy";
import Fingerprint from "./pages/Fingerprint";
import Ledger from "./pages/Ledger";
import Verify from "./pages/Verify";

const links = [
  ["/", "工程册"],
  ["/changes", "变更加"],
  ["/jobs", "编译队"],
  ["/cache", "缓存格"],
  ["/hit", "命中判"],
  ["/invalidate", "作废手"],
  ["/arts", "产物纹"],
  ["/half", "半编途"],
  ["/policy", "策钉页"],
  ["/fp", "指纹核"],
  ["/ledger", "台账读"],
  ["/verify", "对照屏"],
];

export default function App() {
  return (
    <div className="shell">
      <aside className="rail">
        <div className="brand-mark">构</div>
        <div className="brand-name">构缓脊</div>
        <div className="brand-sub">源变更入队后，编译缓存命中或作废必须和产物指纹、台账对得上。</div>
        {links.map(([to, label]) => (
          <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => (isActive ? "on" : "")}>
            {label}
          </NavLink>
        ))}
      </aside>
      <main className="main">
        <Routes>
          <Route path="/" element={<Projects />} />
          <Route path="/changes" element={<Changes />} />
          <Route path="/jobs" element={<Jobs />} />
          <Route path="/cache" element={<Cache />} />
          <Route path="/hit" element={<Hit />} />
          <Route path="/invalidate" element={<Invalidate />} />
          <Route path="/arts" element={<Arts />} />
          <Route path="/half" element={<Half />} />
          <Route path="/policy" element={<Policy />} />
          <Route path="/fp" element={<Fingerprint />} />
          <Route path="/ledger" element={<Ledger />} />
          <Route path="/verify" element={<Verify />} />
        </Routes>
      </main>
    </div>
  );
}
