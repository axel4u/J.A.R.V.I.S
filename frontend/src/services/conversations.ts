import {backendUrl} from './backendUrl';
export type Message={role:'user'|'assistant';text:string;meta?:string};
export type Session={id:string;updated:number;messages:Message[]};
const key='jarvis.conversations.v1';
export function readArchive():Session[]{
 try{const v=JSON.parse(localStorage.getItem(key)||'[]');if(!Array.isArray(v))return [];return v.filter(s=>s&&typeof s.id==='string'&&/^[a-f0-9-]{36}$/i.test(s.id)&&Number.isFinite(s.updated)&&Array.isArray(s.messages)&&s.messages.every((m:Message)=>m&&['user','assistant'].includes(m.role)&&typeof m.text==='string'&&(m.meta===undefined||typeof m.meta==='string'))).slice(0,30).map(s=>({...s,messages:s.messages.slice(-100)}));}catch{return [];}
}
export function saveArchive(sessions:Session[]){localStorage.setItem(key,JSON.stringify(sessions.slice(0,30).map(s=>({...s,messages:s.messages.slice(-100)}))));}
export async function memoryRequest(id:string,method:'GET'|'DELETE',signal:AbortSignal){
 const r=await fetch(backendUrl('/api/v1/conversations/'+encodeURIComponent(id)+'/history'),{method,signal,cache:'no-store'});
 if(!r.ok)throw new Error(r.status===404?'Phase 2 memory API unavailable.':'Memory API returned HTTP '+r.status);
 const v=await r.json();if(v?.conversation_id!==id)throw new Error('Unexpected conversation ID');
 if(method==='DELETE'&&(!Number.isInteger(v.deleted_messages)||v.deleted_messages<0))throw new Error('Deletion not confirmed');
 if(method==='GET'&&(!Array.isArray(v.messages)||!v.messages.every((m:{role:string;content:string})=>m&&['user','assistant'].includes(m.role)&&typeof m.content==='string')))throw new Error('Invalid history response');
 return v;
}
