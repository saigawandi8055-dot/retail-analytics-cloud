"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { apiFetch, API_BASE } from "./api";
import sample from "./sample.json";

const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const columns = ["Order ID","Order Date","Customer ID","Product Name","Category","Region","Sales","Profit","Quantity"];
const csv = [columns, ...sample].map(row => row.join(",")).join("\r\n");

export default function RetailPreview() {
  const [category, filter] = useState("");
  const [metric, select] = useState(6);
  const [busy, setBusy] = useState(false);
  const [message, notify] = useState("");
  const router = useRouter();
  useEffect(() => {
    // One warm-up per visit, independent of the sample and of user authentication.
    fetch(API_BASE+"/health", { signal: AbortSignal.timeout(150000) }).catch(() => {});
  }, []);
  const rows = sample.filter(row => !category || row[4] === category);
  const sum = (list: typeof rows, i: number) => list.reduce((total,row) => total+Number(row[i]),0);
  const revenue = sum(rows,6);
  const profit = sum(rows,7);
  const rank = (index: number) => Array.from(new Set(rows.map(row => row[index]))).map(name => ({
    name, value: sum(rows.filter(row => row[index] === name),metric)
  })).sort((a,b) => b.value-a.value);
  const regions = rank(5);
  const products = rank(3);
  const label = metric === 6 ? "revenue" : "profit";

  async function open() {
    setBusy(true);
    notify("Opening the cloud workspace. The first visit can take a minute or two. You can keep exploring here.");
    try {
      const body = new FormData();
      body.append("file",new Blob([csv],{type:"text/csv"}),"retail_sample_2025.csv");
      const data = await apiFetch("/api/datasets/upload",{method:"POST",body});
      localStorage.setItem("rac_active_dataset",data.id);
      router.push("/dashboard");
    } catch (error) {
      notify("Could not open the workspace. Check your datasets before retrying. "+(error instanceof Error ? error.message : ""));
      setBusy(false);
    }
  }

  return <section id="preview" className="scroll-mt-16 max-w-5xl mx-auto px-4 pt-10 text-[#172554]">
    <div className="card-surface p-5 sm:p-8 space-y-6">
      <div className="flex flex-wrap justify-between items-center gap-3">
        <div>
          <p className="text-xs uppercase tracking-widest font-semibold text-[#168C83]">2025 · Synthetic sample · USD</p>
          <h2 className="font-bold text-2xl mt-1">Retail performance</h2>
        </div>
        <select aria-label="Product category" value={category} onChange={e=>filter(e.target.value)} className="rounded-lg border border-slate-300 p-2 text-sm">
          <option value="">All categories</option>
          {Array.from(new Set(sample.map(r=>r[4]))).map(c=><option key={c}>{c}</option>)}
        </select>
      </div>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {[["Revenue",money.format(revenue)],["Profit",money.format(profit)],["Margin",(100*profit/revenue).toFixed(2)+"%"],["Orders",rows.length]].map(([name,value])=>
          <div key={name} className="rounded-xl bg-[#F7F8FC] p-3"><p className="text-sm text-[#40577F]">{name}</p><strong className="text-base sm:text-xl">{value}</strong></div>)}
      </div>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="font-semibold">Which region leads by {label}?</h3>
        <div className="flex gap-1">{[6,7].map(i=><button key={i} aria-pressed={metric===i} onClick={()=>select(i)} className={"rounded-md px-3 py-1.5 text-sm "+(metric===i?"bg-[#172554] text-white":"bg-[#E9EEF6]")}>{columns[i]}</button>)}</div>
      </div>
      <div className="space-y-3">{regions.map(({name,value},i)=>
        <div key={name} className="flex items-center gap-2 text-sm">
          <span className="w-14">{name}</span>
          <div className="flex-1 bg-[#F7F8FC] rounded"><div className={"h-4 rounded "+(i?"bg-[#6479A6]":"bg-[#168C83]")} style={{width:(100*value/regions[0].value)+"%"}} /></div>
          <span className="w-24 text-right tabular-nums">{money.format(value)}</span>
        </div>)}</div>
      <p aria-live="polite" className="bg-teal-50 p-4 rounded-lg text-sm leading-relaxed">
        <strong>{regions[0].name}</strong> leads {regions[1].name} by {money.format(regions[0].value-regions[1].value)} in {label}.
        Across all regions, <strong>{products[0].name}</strong> generates the most {label} ({money.format(products[0].value)}).
      </p>
      <div className="flex gap-4 items-center flex-wrap text-sm">
        <button disabled={busy} className="rounded-lg bg-[#172554] text-white py-3 px-4 font-semibold disabled:opacity-60" onClick={open}>{busy?"Opening…":"Load full sample into workspace"}</button>
        <a className="underline underline-offset-4" download="retail_sample_2025.csv" href={"data:text/csv;charset=utf-8,"+encodeURIComponent(csv)}>Download all {sample.length} orders</a>
      </div>
      <p role="status" className="text-sm text-[#40577F]">{message || "This preview runs in your browser. Loading the sample saves a copy in your workspace for AI questions, forecasting and exports."}</p>
    </div>
  </section>;
}
