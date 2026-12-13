import type {ProjectAnalysis,Requirement} from "../types";
export const SAMPLE="Build a modern one-page e-commerce website quickly. Customers should be able to buy products online. Add a separate shop page.";
export const EXAMPLES:Record<string,string>={"E-commerce Website":SAMPLE,
"College Management System":"We need a college management system for attendance and marks. Students and staff should log in. Make it simple.",
"Portfolio Website":"Create a clean portfolio website to show my design work, with a contact form. I need it soon."};
export const FIELDS=["Project goal","Deliverables and page count","Required features","Content and content owner","Design direction","Deadline","Budget","Responsibilities","Definition of done"];
const r=(id:string,status:Requirement["status"],title:string,category:string,description:string,evidence?:string):Requirement=>({id,status,title,category,description,evidence});
export const DEMO:ProjectAnalysis={projectName:"E-commerce Website",originalRequest:SAMPLE,isDemo:true,
requirements:[r("1","confirmed","E-commerce website","Deliverable","An e-commerce website","e-commerce website"),
r("2","confirmed","Online purchasing","Feature","Customers can buy products online","Customers should be able to buy products online."),
r("3","unclear","Modern design","Design","No style, colour palette or reference given","modern"),
r("4","unclear","Quick delivery","Timeline","No exact deadline given","quickly"),
r("5","missing","Budget","Budget","To be confirmed"),r("6","missing","Content owner","Content","To be confirmed"),r("7","missing","Definition of done","Acceptance","To be confirmed")],
conflicts:[{id:"c1",title:"Website structure",statement1:"one-page e-commerce website",statement2:"Add a separate shop page.",explanation:"These requirements may contradict each other. Client clarification is required."}],
missingFields:["Budget","Content and content owner","Definition of done","Deadline","Design direction","Responsibilities"],
questions:[{id:"q1",priority:"high",question:"Should the website be one page or have a separate shop page?"},{id:"q2",priority:"high",question:"What is the expected launch date?"},{id:"q3",priority:"high",question:"What must work for you to consider the project complete?"},{id:"q4",priority:"high",question:"What is the budget?"},{id:"q5",priority:"medium",question:"Do you have any design references?"},{id:"q6",priority:"medium",question:"Who will provide the website content?"}]};
