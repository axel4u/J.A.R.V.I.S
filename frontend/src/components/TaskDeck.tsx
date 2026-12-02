import {useEffect,useState} from 'react';
import {fetchPlan,type Plan,type TaskEvent} from '../services/taskEvents';
export function TaskDeck({events,connection}:{events:TaskEvent[];connection:string}){
 const [id,setId]=useState(''),[plan,setPlan]=useState<Plan|null>(null),[error,setError]=useState(''),[refresh,setRefresh]=useState(0);
 const ids=[...new Set(events.map(e=>e.plan_id))].reverse();
 const selected=id||ids[0]||'';
 const latest=events.filter(e=>e.plan_id===selected).at(-1);
 useEffect(()=>{
 if(!selected){setPlan(null);return;}
 const c=new AbortController();let disposed=false;
 setError('');
 const timeout=window.setTimeout(()=>c.abort(),10000);
 fetchPlan(selected,c.signal).then(p=>{if(!disposed)setPlan(p);}).catch(e=>{if(!disposed)setError(c.signal.aborted?'Plan lookup timed out.':String(e));}).finally(()=>window.clearTimeout(timeout));
 return()=>{disposed=true;window.clearTimeout(timeout);c.abort();};
 },[selected,latest,refresh,connection]);
 const current=plan?.plan_id===selected?plan:null;
 const tasks=current?.tasks||[];
 const completed=tasks.filter(t=>t.status==='completed').length;
 return <div className="task-deck"><div className="section-label">04 / EXECUTION TELEMETRY</div><h1>Task operations.</h1><p>Event stream: {connection}. Local development only.</p><label>Observed plan <select value={selected} onChange={e=>setId(e.target.value)}><option value="">Latest observed plan</option>{[...new Set([...ids,...(id?[id]:[])])].map(p=><option key={p}>{p}</option>)}</select></label><form onSubmit={e=>{e.preventDefault();const value=new FormData(e.currentTarget).get('plan');if(typeof value==='string'&&value.trim()){setId(value.trim());setRefresh(n=>n+1);}}}><label>Load persisted plan <input name="plan" maxLength={128} placeholder="Plan ID"/></label><button className="quiet-button">Load</button></form>
 {error&&<p role="alert" className="chat-error">{error}</p>}
 {current&&<><p>Plan: {current.status} · {completed}/{tasks.length} completed</p><progress value={completed} max={Math.max(tasks.length,1)}/><h2>Dependency graph</h2><div className="task-graph">{tasks.map(t=><article key={t.task_id}><small>{t.agent} / {t.status}</small><strong>{t.task_id}: {t.description}</strong><span>Dependencies: {t.dependencies.length?t.dependencies.join(', '):'None'}</span>{t.dependencies.map(d=><div className="dependency-edge" key={d}>{d} → {t.task_id}</div>)}</article>)}</div><h2>Specialist activity</h2>{[...new Set(tasks.map(t=>t.agent))].map(a=><p key={a}>{a}: {tasks.filter(t=>t.agent===a&&t.status==='running').length} running (last fetched snapshot)</p>)}</>}
 <h2>Execution timeline</h2><div className="task-timeline">{events.filter(e=>!selected||e.plan_id===selected).slice(-30).reverse().map((e,i)=><div key={i}><small>{new Date(e.received).toLocaleTimeString()} · received locally</small><p>{e.agent||'Plan'} {e.task_id||e.plan_id}: {e.status}</p></div>)}</div>{!events.length&&<p>No events observed in this connection. Run a reasoning workflow through the local API to generate events.</p>}<p className="local-note">Events are not replayed after reconnect. Snapshots may be stale; refresh using the plan ID. This stream is shared across local development sessions.</p></div>;
}
