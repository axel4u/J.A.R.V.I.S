import {backendUrl} from './backendUrl';
export interface Approval {id:string;action:string;description:string;agent:string;status:string;created_at:string;plan_id?:string|null;task_id?:string|null;tool_name?:string|null;arguments_json?:string|null;arguments_hash?:string|null}
export type Decision='approve'|'reject';
function valid(v:unknown):v is Approval {if(!v||typeof v!=='object')return false;const a=v as Record<string,unknown>;return ['id','action','description','agent','status','created_at'].every(k=>typeof a[k]==='string')&&['plan_id','task_id','tool_name','arguments_json','arguments_hash'].every(k=>a[k]==null||typeof a[k]==='string');}
export async function listApprovals(signal:AbortSignal):Promise<Approval[]>{
 const r=await fetch(backendUrl('/api/v1/approvals'),{signal,cache:'no-store'});if(!r.ok)throw new Error('Approval lookup failed (HTTP '+r.status+')');
 const v=await r.json();if(!Array.isArray(v?.approvals)||!v.approvals.every((a:unknown)=>valid(a)&&a.status==='pending'))throw new Error('Invalid approval response');return v.approvals;
}
export async function recordDecision(id:string,decision:Decision,note:string,signal:AbortSignal):Promise<void>{
 const r=await fetch(backendUrl('/api/v1/approvals/'+encodeURIComponent(id)+'/decision'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({decision,note:note||null}),signal});
 if(!r.ok)throw new Error('Decision not confirmed (HTTP '+r.status+'). Refresh before retrying.');
 const v=await r.json();if(v?.id!==id||v.status!==(decision==='approve'?'approved':'rejected')||v.execution!=='not_executed')throw new Error('Unexpected decision response. Refresh to verify.');
}
