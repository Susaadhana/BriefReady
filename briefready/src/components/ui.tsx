import {useState} from "react";import {Link} from "react-router-dom";import {FileCheck2,Menu} from "lucide-react";
export const toast=(m:string)=>window.dispatchEvent(new CustomEvent("toast",{detail:m}));
export const copy=(t:string)=>navigator.clipboard.writeText(t).then(()=>toast("Copied"),()=>toast("Copy failed. Select the text and copy it."));
export function Navbar(){const [open,setOpen]=useState(false);
 return <header className="sticky top-0 z-10 border-b border-white/10 bg-bg/80 backdrop-blur"><nav className="mx-auto flex max-w-6xl flex-wrap items-center justify-between p-4">
 <Link to="/" className="flex items-center gap-2 font-extrabold"><FileCheck2 className="text-accent"/>BriefReady</Link>
 <button className="btn sm:hidden" aria-label="Menu" aria-expanded={open} onClick={()=>setOpen(!open)}><Menu size={18}/></button>
 <div className={`${open?"flex":"hidden"} w-full flex-col gap-3 pt-3 text-sm sm:flex sm:w-auto sm:flex-row sm:items-center sm:pt-0`} onClick={()=>setOpen(false)}>
 <Link to="/">Home</Link><Link to="/#how">How it works</Link><Link to="/#features">Features</Link><Link to="/workspace" className="btn primary">Get started</Link></div></nav></header>}
export const Footer=()=><footer className="border-t border-white/10 p-8 text-center text-sm text-mute"><b className="text-ink">BriefReady</b><p>Turn unclear ideas into clear project briefs.</p><p className="my-2 space-x-4"><Link to="/#features">Features</Link><Link to="/#how">About</Link></p>© 2026 Team Achivers</footer>;
