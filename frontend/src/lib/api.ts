export const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
export type User = { id:number; email?:string|null; username:string; display_name:string; bio:string; avatar_url:string|null; followers_count:number; following_count:number; is_following:boolean };
export type Post = { id:number; content:string; media_url:string|null; created_at:string; author:User; likes_count:number; comments_count:number; liked_by_me:boolean };
export type Comment = { id:number; content:string; created_at:string; user:User };
export function token(){ if(typeof window === "undefined") return null; return localStorage.getItem("koneya_token"); }
export async function api<T>(path:string, options:RequestInit = {}):Promise<T>{
 const headers = new Headers(options.headers); headers.set("Content-Type","application/json"); const t=token(); if(t) headers.set("Authorization",`Bearer ${t}`);
 const res=await fetch(`${API}${path}`,{...options,headers,cache:"no-store"});
 if(!res.ok){let message="Une erreur est survenue.";try{const data=await res.json();message=typeof data.detail==="string"?data.detail:message;}catch{} throw new Error(message);}
 if(res.status===204) return undefined as T; return res.json() as Promise<T>;
}
export function initials(name:string){return name.trim().split(/\s+/).slice(0,2).map(x=>x[0]).join("").toUpperCase()||"K";}
