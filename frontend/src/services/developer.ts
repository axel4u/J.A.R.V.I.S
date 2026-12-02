import {backendUrl} from './backendUrl';
export type Entry={name:string;directory:boolean};
export async function developerRequest(path:string,signal:AbortSignal,body?:object):Promise<Record<string,unknown>>{
 const r=await fetch(backendUrl('/api/v1'+path),{signal,cache:'no-store',...(body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{})});
 if(!r.ok)throw new Error(r.status===404?'Developer API unavailable. Phase 2 backend is required.':'Developer API returned HTTP '+r.status+'. Check workspace and model configuration.');
 const v=await r.json();if(!v||typeof v!=='object'||Array.isArray(v))throw new Error('Invalid response');return v;
}
export function entries(v:unknown):Entry[]{if(!Array.isArray(v)||!v.every(a=>a&&typeof a.name==='string'&&typeof a.directory==='boolean'&&!/[\\/]/.test(a.name)&&!a.name.startsWith('.')))throw new Error('Invalid directory response');return v;}
