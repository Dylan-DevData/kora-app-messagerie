"use client";
import { ReactNode } from "react";
import { initials } from "@/lib/api";
export function Avatar({name,url,size=42}:{name:string;url?:string|null;size?:number}){return url?/* eslint-disable @next/next/no-img-element */ <img src={url} alt={name} className="avatar" style={{width:size,height:size,objectFit:"cover"}}/>:<span className="avatar" aria-label={name} style={{width:size,height:size,fontSize:size*.34}}>{initials(name)}</span>}
export function Alert({children,tone="error"}:{children:ReactNode;tone?:"error"|"success"}){return <div role={tone==="error"?"alert":"status"} className={`status ${tone}`}>{children}</div>}
export function Loading(){return <div className="panel" style={{padding:24,color:"var(--muted)"}} aria-live="polite">Chargement…</div>}
export function Empty({title,children,action}:{title:string;children:ReactNode;action?:ReactNode}){return <div className="panel" style={{padding:"34px 25px",textAlign:"center"}}><div style={{fontWeight:750,fontSize:19,marginBottom:7}}>{title}</div><div className="muted">{children}</div>{action&&<div style={{marginTop:18}}>{action}</div>}</div>}
