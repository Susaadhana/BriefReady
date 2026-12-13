import {useEffect,useState} from "react";
export function useStored<T>(key:string,init:T){
  const [v,set]=useState<T>(()=>{try{const s=localStorage.getItem(key);return s?JSON.parse(s):init}catch{return init}});
  useEffect(()=>{try{localStorage.setItem(key,JSON.stringify(v))}catch{}},[key,v]);
  return [v,set] as const;
}
