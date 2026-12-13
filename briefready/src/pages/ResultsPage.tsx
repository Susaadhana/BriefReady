import {useState} from "react";import {Link} from "react-router-dom";
import type {ProjectAnalysis,Requirement} from "../types";import {FIELDS} from "../data/mockData";import {copy,toast} from "../components/ui";
const tone={confirmed:"border-l-green-400",unclear:"border-l-amber-400",missing:"border-l-red-400"};
export default function Results({a,update,fields,setFields}:{a:ProjectAnalysis;update:(a:ProjectAnalysis)=>void;fields:Record<string,string>;setFields:(f:Record<string,string>)=>void}){
const [tab,setTab]=useState("all"),[edit,setEdit]=useState("");
const n=(s:string)=>a.requirements.filter(r=>r.status===s).length;
const total=a.requirements.length,score=Math.round(100*n("confirmed")/Math.max(1,total+a.conflicts.length));
const patch=(id:string,p:Partial<Requirement>)=>update({...a,requirements:a.requirements.map(r=>r.id===id?{...r,...p}:r)});
const setQ=(id:string,question:string)=>update({...a,questions:a.questions.map(q=>q.id===id?{...q,question}:q)});
return <main className="mx-auto max-w-6xl space-y-8 px-4 py-8">
<div className="flex flex-wrap items-center gap-2"><h1 className="mr-auto text-3xl font-extrabold">{a.projectName}</h1><Link className="btn" to="/workspace">New analysis</Link><button className="btn" onClick={()=>toast("Export is coming soon")}>Export</button><Link className="btn primary" to="/brief">Open brief</Link></div>
{a.isDemo&&<p className="rounded-lg bg-amber-500/15 p-3 text-sm text-amber-200">Demonstration data for the sample e-commerce request. This is not AI analysis of your text.</p>}
<p className="box text-mute">Original request: “{a.originalRequest}”</p>
<div className="grid grid-cols-2 gap-3 md:grid-cols-5">{[["Total",total],["Confirmed",n("confirmed")],["Unclear",n("unclear")],["Missing",n("missing")],["Conflicts",a.conflicts.length]].map(([l,v])=><div className="box" key={l}><b className="text-3xl">{v}</b><p className="text-sm text-mute">{l}</p></div>)}</div>
<div><p className="text-sm">Completeness {score}% <span className="text-mute">(confirmed ÷ (requirements + conflicts))</span></p><progress className="w-full accent-indigo-500" value={score} max={100}/></div>
{a.conflicts.map(c=><section key={c.id} className="rounded-2xl border border-rose-500/60 bg-rose-500/10 p-5"><h2 className="font-extrabold">Conflict detected: {c.title}</h2><div className="my-3 grid gap-3 sm:grid-cols-2"><blockquote className="box">“{c.statement1}”</blockquote><blockquote className="box">“{c.statement2}”</blockquote></div><p className="text-sm">{c.explanation}</p></section>)}
<div className="flex flex-wrap gap-2">{["all","confirmed","unclear","missing"].map(t=><button key={t} aria-pressed={tab===t} className={`btn capitalize ${tab===t?"primary":""}`} onClick={()=>setTab(t)}>{t}</button>)}</div>
<div className="grid gap-3 md:grid-cols-2">{a.requirements.filter(r=>tab==="all"||r.status===tab).map(r=><article key={r.id} className={`box border-l-4 ${tone[r.status]}`}><p className="text-xs capitalize text-mute">{r.status}, {r.category}</p>
{edit===r.id?<><input aria-label="Title" className="field my-1" value={r.title} onChange={e=>patch(r.id,{title:e.target.value})}/><textarea aria-label="Description" className="field" value={r.description} onChange={e=>patch(r.id,{description:e.target.value})}/></>:<><h3 className="font-semibold">{r.title}</h3><p>{r.description}</p></>}
{r.evidence&&<p className="my-2 text-sm text-mute">Evidence: “{r.evidence}”</p>}<button className="btn" onClick={()=>setEdit(edit===r.id?"":r.id)}>{edit===r.id?"Done":"Edit"}</button></article>)}</div>
<section className="box"><h2 className="mb-3 text-xl font-extrabold">Project checklist</h2><div className="grid gap-3 sm:grid-cols-2">{FIELDS.map(f=><label key={f} className="text-sm">{f}<input className="field mt-1" placeholder="To be confirmed" value={fields[f]||""} onChange={e=>setFields({...fields,[f]:e.target.value})}/></label>)}</div></section>
<section className="box"><div className="mb-3 flex flex-wrap justify-between gap-2"><h2 className="text-xl font-extrabold">Questions to ask your client</h2><button className="btn primary" onClick={()=>copy(a.questions.map((q,i)=>`${i+1}. ${q.question}`).join("\n"))}>Copy all questions</button></div>
{a.questions.map(q=><div key={q.id} className="flex items-center gap-2 py-1"><span className={`w-16 text-xs capitalize ${q.priority==="high"?"text-rose-400":"text-amber-400"}`}>{q.priority}</span><input aria-label="Question" className="field" value={q.question} onChange={e=>setQ(q.id,e.target.value)}/><button className="btn" onClick={()=>copy(q.question)}>Copy</button></div>)}</section></main>}
