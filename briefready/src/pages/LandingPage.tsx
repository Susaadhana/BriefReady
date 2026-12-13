import {useEffect} from "react";import {Link,useLocation} from "react-router-dom";import {motion} from "framer-motion";
import {Footer} from "../components/ui";
const F=[["Smart requirement extraction","Pull deliverables, features, deadlines and constraints from client requests."],["Evidence-based classification","Every confirmed requirement is backed by an exact quote."],["Conflict detection","Spot contradictory statements before development begins."],["Missing information detection","See what the client hasn’t told you yet."]];
const S=["Paste your project request","AI extracts requirements","Validate the information","Classify requirements","Review and edit the brief","Copy clarifying questions"];
export default function Landing(){const {hash}=useLocation();useEffect(()=>{document.querySelector(hash||"body")?.scrollIntoView({behavior:"smooth"})},[hash]);
return <><main className="mx-auto max-w-6xl px-4">
<section className="relative grid items-center gap-10 py-20 lg:grid-cols-2">
<div className="pointer-events-none absolute -top-10 left-1/3 h-72 w-72 rounded-full bg-accent/25 blur-3xl motion-safe:animate-pulse"/>
<div className="relative"><h1 className="text-5xl font-extrabold tracking-tight md:text-7xl">Stop Guessing. Start Building.</h1><p className="my-6 max-w-xl text-lg text-mute">Transform vague project requests into structured, evidence-backed briefs. Identify missing requirements, detect contradictions and ask the right questions before development begins.</p>
<div className="flex flex-wrap gap-3"><Link className="btn primary" to="/workspace">Create your first brief</Link><Link className="btn" to="/#how">See how it works</Link></div></div>
<motion.figure initial={{opacity:0,y:24}} animate={{opacity:1,y:0}} className="box relative text-xl leading-10 shadow-2xl shadow-accent/20">
“Build a <mark className="bg-amber-500/30">modern</mark> <mark className="bg-rose-500/40">one-page</mark> e-commerce website <mark className="bg-amber-500/30">quickly</mark>. <mark className="bg-green-500/30">Customers should be able to buy products online.</mark> Add a <mark className="bg-rose-500/40">separate shop page</mark>.”
<figcaption className="mt-4 flex gap-4 text-sm"><span className="text-green-400">Confirmed</span><span className="text-amber-400">Unclear</span><span className="text-rose-400">Conflict</span></figcaption></motion.figure></section>
<section id="features" className="grid gap-4 py-10 sm:grid-cols-2">{F.map(([t,d])=><div key={t} className="box"><h3 className="font-semibold">{t}</h3><p className="mt-2 text-mute">{d}</p></div>)}</section>
<section id="how" className="py-10"><h2 className="mb-6 text-3xl font-extrabold">How it works</h2><ol className="grid list-inside list-decimal gap-4 sm:grid-cols-3">{S.map(s=><li key={s} className="border-t border-accent/50 pt-3">{s}</li>)}</ol></section>
<section className="py-20 text-center"><h2 className="mb-6 text-3xl font-extrabold">Your next project deserves a clearer beginning.</h2><Link className="btn primary" to="/workspace">Get started</Link></section></main><Footer/></>}
