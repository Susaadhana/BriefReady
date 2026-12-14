import {useCallback,useEffect,useState} from "react";import {Navigate,useLocation,useNavigate} from "react-router-dom";import {Check,Loader2} from "lucide-react";
import {analyze} from "../services/analysisService";import type {ProjectAnalysis} from "../types";
const S=["Reading project description","Extracting requirements","Checking supporting evidence","Identifying missing information","Detecting contradictions","Preparing your project brief"];
export default function Loading({done}:{done:(a:ProjectAnalysis)=>void}){const text=useLocation().state as string|null;const nav=useNavigate();const [i,setI]=useState(0),[err,setErr]=useState(""),[tries,setTries]=useState(0);
const finish=useCallback(done,[]);
useEffect(()=>{if(!text)return;let live=true;setErr("");setI(0);const t=setInterval(()=>setI(n=>Math.min(n+1,5)),480);
analyze(text).then(a=>{if(live){finish(a);window.getSelection()?.removeAllRanges();nav("/results",{replace:true})}}).catch(e=>{if(live)setErr((e as Error)?.message||"Something went wrong. Please try again.")});return()=>{live=false;clearInterval(t)}},[tries]);
if(!text)return <Navigate to="/workspace"/>;
return <main className="mx-auto max-w-md px-4 py-24" aria-live="polite"><h1 className="mb-8 text-3xl font-extrabold">{err?"Analysis didn’t finish":"Understanding your project..."}</h1>
{err?<div role="alert"><p className="mb-6 rounded-lg bg-rose-500/10 p-3 text-sm text-rose-200">{err}</p><div className="flex gap-2"><button className="btn primary" onClick={()=>setTries(tries+1)}>Retry</button><button className="btn" onClick={()=>nav("/workspace")}>Edit request</button></div></div>:S.map((s,n)=><p key={s} className={`flex gap-3 py-2 ${n>i?"text-mute/50":""}`}>{n<i?<Check className="text-green-400"/>:<Loader2 className={n===i?"animate-spin text-accent":"opacity-20"}/>}{s}</p>)}</main>}
