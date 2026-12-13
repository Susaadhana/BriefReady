export type Status="confirmed"|"unclear"|"missing";
export interface Requirement{id:string;title:string;description:string;status:Status;evidence?:string;category:string}
export interface Conflict{id:string;title:string;statement1:string;statement2:string;explanation:string}
export interface ClientQuestion{id:string;question:string;priority:"high"|"medium"|"low"}
export interface ProjectAnalysis{projectName:string;originalRequest:string;requirements:Requirement[];conflicts:Conflict[];missingFields:string[];questions:ClientQuestion[];isDemo?:boolean}
export type Brief=Record<string,string[]>;
