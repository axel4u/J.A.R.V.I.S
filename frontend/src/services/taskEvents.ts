import {backendUrl,eventUrl} from './backendUrl';
import {useEffect,useState} from 'react';
export type TaskEvent={type:'task.state'|'plan.state';plan_id:string;status:string;task_id?:string;agent?:string;received:number};
export function useTaskEvents(){
 const [events,setEvents]=useState<TaskEvent[]>([]);
 const [connection,setConnection]=useState('connecting');
 useEffect(()=>{
 let disposed=false, socket:WebSocket|undefined,timer:number|undefined;
 function connect(){
 if(disposed)return;
 setConnection('connecting');
 try{socket=new WebSocket(eventUrl());}catch{setConnection('disconnected');timer=window.setTimeout(connect,3000);return;}
 socket.onopen=()=>{if(!disposed){setEvents([]);setConnection('connected');}};
 socket.onmessage=e=>{if(disposed||typeof e.data!=='string'||e.data.length>16000)return;try{const v=JSON.parse(e.data);if(!v||!['task.state','plan.state'].includes(v.type)||typeof v.plan_id!=='string'||typeof v.status!=='string'||(v.type==='task.state'&&(typeof v.task_id!=='string'||typeof v.agent!=='string')))return;setEvents(old=>[...old,{type:v.type,plan_id:v.plan_id,status:v.status,task_id:v.task_id,agent:v.agent,received:Date.now()}].slice(-200));}catch{/* ignore malformed events */}};
 socket.onerror=()=>socket?.close();
 socket.onclose=()=>{if(!disposed){setConnection('disconnected');timer=window.setTimeout(connect,3000);}};
 }
 connect();return()=>{disposed=true;window.clearTimeout(timer);socket?.close();};
 },[]);
 return {events,connection};
}
export interface TaskNode{task_id:string;description:string;agent:string;status:string;dependencies:string[]}
export interface Plan{plan_id:string;status:string;tasks:TaskNode[]}
export async function fetchPlan(id:string,signal:AbortSignal):Promise<Plan>{
 const r=await fetch(backendUrl('/api/v1/tasks/'+encodeURIComponent(id)),{signal,cache:'no-store'});
 if(!r.ok)throw new Error('Plan unavailable (HTTP '+r.status+')');
 const p=await r.json();
 if(!p||p.plan_id!==id||typeof p.status!=='string'||!Array.isArray(p.tasks)||!p.tasks.every((t:TaskNode)=>t&&typeof t.task_id==='string'&&typeof t.description==='string'&&typeof t.agent==='string'&&typeof t.status==='string'&&Array.isArray(t.dependencies)&&t.dependencies.every(d=>typeof d==='string')))throw new Error('Unexpected plan response');
 return p;
}
