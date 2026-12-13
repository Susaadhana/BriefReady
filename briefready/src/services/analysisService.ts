import {DEMO} from "../data/mockData";
import type {ProjectAnalysis} from "../types";
/** A "confirmed" item must quote the source exactly, else it is downgraded. */
const validate=(a:ProjectAnalysis,source:string):ProjectAnalysis=>({...a,requirements:a.requirements.map(r=>r.status==="confirmed"&&!(r.evidence&&source.includes(r.evidence))?{...r,status:"unclear"}:r)});
/** MOCK until VITE_API_URL points to a serverless endpoint (keys stay on the server). */
export async function analyze(text:string):Promise<ProjectAnalysis>{
  const url=(import.meta as any).env.VITE_API_URL;
  if(url){const res=await fetch(url,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({request:text})});
    if(!res.ok)throw new Error("Analysis failed");
    return validate({...(await res.json()),originalRequest:text},text);}
  await new Promise(r=>setTimeout(r,3000));
  return {...validate(DEMO,DEMO.originalRequest),originalRequest:text};
}
