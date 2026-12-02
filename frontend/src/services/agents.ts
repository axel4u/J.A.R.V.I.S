import {backendUrl} from './backendUrl';
export interface Agent {id:string;name:string;description:string;status:string}
export interface AgentRegistry {agents:Agent[];workflow_engine:string}
export async function fetchAgents(signal:AbortSignal):Promise<AgentRegistry>{
 const response=await fetch(backendUrl('/api/v1/agents'),{signal,cache:'no-store'});
 if(!response.ok)throw new Error('Registry unavailable (HTTP '+response.status+').');
 const data=await response.json();
 if(!data||!Array.isArray(data.agents)||typeof data.workflow_engine!=='string'||!data.agents.every((a:unknown)=>{if(!a||typeof a!=='object')return false;const v=a as Record<string,unknown>;return ['id','name','description','status'].every(k=>typeof v[k]==='string');}))throw new Error('Invalid agent registry response.');
 if(new Set(data.agents.map((a:Agent)=>a.id)).size!==data.agents.length)throw new Error('Duplicate agent identifiers.');
 return data;
}
