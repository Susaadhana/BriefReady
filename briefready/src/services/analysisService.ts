import {DEMO} from "../data/mockData";
import type {ProjectAnalysis} from "../types";

/** Same limits as the backend (MIN_REQUEST_CHARS / MAX_REQUEST_CHARS). */
export const MIN_CHARS=10,MAX_CHARS=8000;
const TIMEOUT_MS=90_000;

const env=(import.meta as any).env as Record<string,string|undefined>;
/** Backend base URL, e.g. https://briefready-api.onrender.com (no trailing slash, no /api).
 *  VITE_API_URL (full endpoint URL) is still accepted for backwards compatibility. */
const BASE=(env.VITE_API_BASE_URL||"").trim().replace(/\/+$/,"");
const LEGACY=(env.VITE_API_URL||"").trim();
export const apiUrl=(path:string)=>BASE?`${BASE}${path}`:"";
const ANALYZE_URL=BASE?apiUrl("/api/analyze"):LEGACY;
/** true when no backend is configured: the app shows demo data instead of calling the API. */
export const DEMO_MODE=!ANALYZE_URL;

/** Returns an error message for invalid input, or "" when the text can be sent. */
export function checkRequest(text:string):string{const t=text.trim();
  if(!t)return "Enter a project request first.";
  if(t.length<MIN_CHARS)return `Describe the project in at least ${MIN_CHARS} characters.`;
  if(text.length>MAX_CHARS)return `The request is too long (maximum ${MAX_CHARS} characters).`;
  if(!/\p{L}/u.test(t))return "The request must contain words describing the project.";
  return "";}

/** A "confirmed" item must quote the source exactly, else it is downgraded. */
const validate=(a:ProjectAnalysis,source:string):ProjectAnalysis=>({...a,requirements:a.requirements.map(r=>r.status==="confirmed"&&!(r.evidence&&source.includes(r.evidence))?{...r,status:"unclear"}:r)});

/** Turns any failure into a short message the user can understand. */
async function readError(res:Response):Promise<string>{
  let detail="";try{const j=await res.json();detail=typeof j?.detail==="string"?j.detail:""}catch{/* not JSON */}
  if(res.status===429)return detail||"Too many requests. Please wait a minute and try again.";
  if(res.status===422)return detail.replace(/^request:\s*/,"").replace(/'request'/g,"The request")||"The request was not accepted. Please check the text.";
  if(res.status===503&&!detail)return "The analysis service is temporarily unavailable.";
  return detail||`The server returned an error (HTTP ${res.status}).`;}

async function callApi(text:string):Promise<ProjectAnalysis>{
  const ctl=new AbortController();const timer=setTimeout(()=>ctl.abort(),TIMEOUT_MS);
  let res:Response;
  try{res=await fetch(ANALYZE_URL,{method:"POST",headers:{"Content-Type":"application/json",Accept:"application/json"},body:JSON.stringify({request:text}),signal:ctl.signal});}
  catch(e){throw new Error((e as Error).name==="AbortError"?"The analysis took too long. Please try again.":"Can’t reach the BriefReady server. Check your connection, or the server may be starting up (free hosting can take up to a minute). Please retry.");}
  finally{clearTimeout(timer);}
  if(!res.ok)throw new Error(await readError(res));
  let data:ProjectAnalysis;try{data=await res.json()}catch{throw new Error("The server sent an unreadable response.")}
  if(!data||!Array.isArray(data.requirements))throw new Error("The server sent an incomplete analysis.");
  return validate({...data,conflicts:data.conflicts??[],missingFields:data.missingFields??[],questions:data.questions??[],originalRequest:text},text);}

/** One request per text at a time: repeated calls while it is running share the same promise. */
let inflight:{text:string;p:Promise<ProjectAnalysis>}|null=null;
export function analyze(text:string):Promise<ProjectAnalysis>{
  if(inflight&&inflight.text===text)return inflight.p;
  const p=(async()=>{
    if(!DEMO_MODE)return callApi(text);
    await new Promise(r=>setTimeout(r,3000));
    return {...validate(DEMO,DEMO.originalRequest),originalRequest:text};})();
  inflight={text,p};
  const clear=()=>{if(inflight?.p===p)inflight=null};p.then(clear,clear);
  return p;}

/** Downloads the brief as a PDF from the backend (POST /api/export/pdf). */
export async function exportPdf(a:ProjectAnalysis):Promise<void>{
  if(!BASE)throw new Error(DEMO_MODE?"PDF export needs the backend. Set VITE_API_BASE_URL.":"PDF export needs VITE_API_BASE_URL.");
  let res:Response;
  try{res=await fetch(apiUrl("/api/export/pdf"),{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(a)});}
  catch{throw new Error("Can’t reach the BriefReady server. Please try again.");}
  if(!res.ok)throw new Error(await readError(res));
  const blob=await res.blob();const name=/filename="([^"]+)"/.exec(res.headers.get("Content-Disposition")||"")?.[1]||"project-brief.pdf";
  const url=URL.createObjectURL(blob);const link=Object.assign(document.createElement("a"),{href:url,download:name});
  document.body.appendChild(link);link.click();link.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);}
