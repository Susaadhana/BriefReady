import {useEffect,useState} from "react";import {Navigate,Route,Routes} from "react-router-dom";
import {Navbar} from "./components/ui";import {useStored} from "./hooks/useStored";import type {Brief,ProjectAnalysis} from "./types";
import Landing from "./pages/LandingPage";import Workspace from "./pages/WorkspacePage";import Loading from "./pages/LoadingPage";import Results from "./pages/ResultsPage";import Editor,{makeBrief} from "./pages/BriefEditorPage";
export default function App(){const [a,setA]=useStored<ProjectAnalysis|null>("br-analysis",null);const [fields,setFields]=useStored<Record<string,string>>("br-fields",{});const [brief,setBrief]=useStored<Brief|null>("br-brief",null);const [msg,setMsg]=useState("");
useEffect(()=>{let t:number;const f=(e:Event)=>{setMsg((e as CustomEvent).detail);clearTimeout(t);t=window.setTimeout(()=>setMsg(""),2500)};addEventListener("toast",f);return()=>removeEventListener("toast",f)},[]);
const none=<Navigate to="/workspace"/>;
return <><Navbar/><Routes><Route path="/" element={<Landing/>}/><Route path="/workspace" element={<Workspace/>}/>
<Route path="/analyzing" element={<Loading done={x=>{setA(x);setFields({});setBrief(null)}}/>}/>
<Route path="/results" element={a?<Results a={a} update={x=>{setA(x);setBrief(null)}} fields={fields} setFields={f=>{setFields(f);setBrief(null)}}/>:none}/>
<Route path="/brief" element={a?<Editor initial={brief??makeBrief(a,fields)} save={setBrief}/>:none}/><Route path="*" element={<Navigate to="/"/>}/></Routes>
<div role="status" className={msg?"fixed bottom-4 right-4 z-20 rounded-lg bg-accent px-4 py-2 text-sm":"sr-only"}>{msg}</div></>}
