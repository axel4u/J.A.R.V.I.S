import {useEffect,useRef,useState} from 'react';
import {listApprovals,recordDecision,type Approval,type Decision} from '../services/approvals';
export function ApprovalDeck(){
 const [items,setItems]=useState<Approval[]>([]),[loading,setLoading]=useState(true),[revision,setRevision]=useState(0),[error,setError]=useState(''),[notice,setNotice]=useState('');
 const [selection,setSelection]=useState<{item:Approval;decision:Decision}|null>(null),[note,setNote]=useState(''),[busy,setBusy]=useState(false);
 const active=useRef<AbortController|null>(null);
 useEffect(()=>()=>{active.current?.abort();active.current=null;},[]);
 useEffect(()=>{const c=new AbortController();let disposed=false;setLoading(true);setItems([]);setError('');setSelection(null);
 const timer=window.setTimeout(()=>c.abort(),10000);
 listApprovals(c.signal).then(v=>{if(!disposed)setItems(v);}).catch(e=>{if(!disposed)setError(String(e));}).finally(()=>{window.clearTimeout(timer);if(!disposed)setLoading(false);});
 return()=>{disposed=true;c.abort();window.clearTimeout(timer);};},[revision]);
 async function confirm(){if(!selection||active.current)return;const {item,decision}=selection;const c=new AbortController();active.current=c;setBusy(true);setError('');setNotice('');const timer=window.setTimeout(()=>c.abort(),15000);
 try{await recordDecision(item.id,decision,note,c.signal);if(active.current!==c)return;setNotice('Decision recorded: '+decision+'. No execution performed.');setItems(v=>v.filter(a=>a.id!==item.id));}
 catch(e){if(active.current===c){setError('Decision outcome may be uncertain. Refresh before retrying. '+String(e));setItems([]);}}
 finally{window.clearTimeout(timer);if(active.current===c){active.current=null;setBusy(false);setSelection(null);setNote('');}}}
 return <div className="approval-deck"><div className="section-label">05 / HUMAN AUTHORIZATION</div><h1>Permission control.</h1><p>Review requested actions. Decisions do not execute actions.</p><div className="approval-summary"><strong>{loading?'Checking…':error?'Queue unverified':items.length+' pending'}</strong><button className="quiet-button" disabled={busy||loading} onClick={()=>setRevision(n=>n+1)}>Refresh queue</button></div>
 {error&&<p role="alert" className="chat-error">{error}</p>}{notice&&<p role="status">{notice}</p>}
 {!loading&&!error&&!items.length&&<p>No pending approvals returned.</p>}
 {items.map(a=><article className="approval-item" key={a.id}><small>AUTHORIZATION REQUIRED · {a.agent}</small><h2>{a.action}</h2><p>{a.description}</p><dl><dt>Request ID</dt><dd>{a.id}</dd><dt>Created</dt><dd>{a.created_at}</dd>{a.plan_id&&<><dt>Plan</dt><dd>{a.plan_id}</dd></>}{a.task_id&&<><dt>Task</dt><dd>{a.task_id}</dd></>}{a.tool_name&&<><dt>Tool</dt><dd>{a.tool_name}</dd><dt>Arguments</dt><dd><pre>{a.arguments_json??'Unavailable'}</pre></dd><dt>Arguments hash</dt><dd>{a.arguments_hash??'Unavailable'}</dd></>}</dl><div className="approval-actions">{(['approve','reject'] as const).map(d=><button key={d} className="quiet-button" disabled={busy||!!selection|| (d==='approve'&&a.action==='execute_tool'&&(!a.tool_name||!a.arguments_json||!a.arguments_hash))} onClick={()=>{setSelection({item:a,decision:d});setNote('');}}>{d==='approve'?'Review approval':'Review rejection'}</button>)}</div></article>)}
 {selection&&<section className="approval-confirm" aria-label="Confirm decision"><h2>Confirm {selection.decision}</h2><p>{selection.item.description}</p><p>Request: {selection.item.id}. This records a decision only; approved requests may be used by a separate authorized execution process.</p><label>Optional decision note<textarea value={note} maxLength={1000} disabled={busy} onChange={e=>setNote(e.target.value)}/></label><div className="approval-actions"><button className="quiet-button" disabled={busy} onClick={()=>setSelection(null)}>Cancel</button><button className="quiet-button" disabled={busy} onClick={confirm}>{busy?'Recording…':'Confirm '+selection.decision}</button></div></section>}
 <p className="local-note">Trusted local development only. No automatic resume, tool invocation, bulk approval or global permission changes.</p></div>;
}
