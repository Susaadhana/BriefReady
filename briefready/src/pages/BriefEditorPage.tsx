import {useState} from "react";import {Link} from "react-router-dom";import type {Brief,ProjectAnalysis} from "../types";import {copy,toast} from "../components/ui";
export function makeBrief(a:ProjectAnalysis,f:Record<string,string>):Brief{const c=a.requirements.filter(r=>r.status==="confirmed");const get=(k:string)=>f[k]?[f[k]]:[];
return {"Project overview":[a.originalRequest],"Project goals":get("Project goal"),"Confirmed deliverables":c.filter(r=>r.category==="Deliverable").map(r=>r.description),"Required features":c.filter(r=>r.category==="Feature").map(r=>r.description),
"Constraints":[...c.filter(r=>!["Deliverable","Feature"].includes(r.category)).map(r=>r.description),...get("Budget")],"Timeline":get("Deadline"),"Responsibilities":get("Responsibilities"),
"Outstanding questions":[...a.questions.map(q=>q.question),...a.requirements.filter(r=>r.status==="unclear").map(r=>`Unclear: ${r.title}`),...a.conflicts.map(x=>`Disputed: “${x.statement1}” vs “${x.statement2}”`)]}}
export default function Editor({initial,save}:{initial:Brief;save:(b:Brief)=>void}){const [b,set]=useState(initial);
const change=(k:string,v:string[])=>set({...b,[k]:v});
return <main className="mx-auto max-w-3xl px-4 py-10"><div className="mb-6 flex flex-wrap gap-2"><h1 className="mr-auto text-3xl font-extrabold">Your project brief</h1><Link className="btn" to="/results">Back</Link>
<button className="btn" onClick={()=>copy(Object.entries(b).map(([k,v])=>`${k}\n${v.length?v.map(x=>"- "+x).join("\n"):"- To be confirmed"}`).join("\n\n"))}>Copy brief</button><button className="btn primary" onClick={()=>{save(b);toast("Saved on this device")}}>Save changes</button></div>
<div className="box space-y-6">{Object.entries(b).map(([k,v])=><section key={k}><h2 className="mb-2 font-extrabold">{k}</h2>{!v.length&&<p className="text-sm text-mute">To be confirmed</p>}
{v.map((x,i)=><div key={i} className="mb-2 flex gap-2"><textarea aria-label={k} rows={2} className="field" value={x} onChange={e=>change(k,v.map((o,j)=>j===i?e.target.value:o))}/><button className="btn" onClick={()=>change(k,v.filter((_,j)=>j!==i))}>Delete</button></div>)}
<button className="btn" onClick={()=>change(k,[...v,""])}>Add</button></section>)}</div></main>}
