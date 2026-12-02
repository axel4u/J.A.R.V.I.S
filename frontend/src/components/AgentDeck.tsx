import {useEffect,useState} from 'react';
import {fetchAgents,type AgentRegistry} from '../services/agents';
const signatures:Record<string,string>={executive:'M12 3L21 12 12 21 3 12Z M12 7V17 M7 12H17',developer:'M8 6L2 12 8 18 M16 6L22 12 16 18 M14 4L10 20',research:'M15 15L21 21 M17 10A7 7 0 1 1 3 10A7 7 0 1 1 17 10',communication:'M3 5H21V16H10L5 21V16H3Z M7 9H17 M7 12H14',academic:'M2 8L12 3 22 8 12 13Z M6 11V17L12 20 18 17V11',monitoring:'M2 12H6L9 5 14 19 17 12H22'};
export function AgentDeck(){
 const [registry,setRegistry]=useState<AgentRegistry|null>(null);
 const [error,setError]=useState('');
 const [loading,setLoading]=useState(true);
 const [revision,setRevision]=useState(0);
 const [selected,setSelected]=useState<string|null>(null);
 useEffect(()=>{
  const controller=new AbortController();let disposed=false;
  setLoading(true);setError('');setRegistry(null);
  const timeout=window.setTimeout(()=>controller.abort(),10000);
  fetchAgents(controller.signal).then(data=>{if(!disposed)setRegistry(data);}).catch(err=>{if(!disposed)setError(controller.signal.aborted?'Registry request timed out.':err instanceof Error?err.message:'Registry unavailable.');}).finally(()=>{window.clearTimeout(timeout);if(!disposed)setLoading(false);});
  return()=>{disposed=true;window.clearTimeout(timeout);controller.abort();};
 },[revision]);
 const agent=registry?.agents.find(a=>a.id===selected);
 return <div className="agent-deck"><div className="agent-heading"><div><div className="section-label">03 / SPECIALIST NETWORK</div><h1>Intelligence, specialized.</h1><p>Capabilities from the local backend registry.</p></div><button className="quiet-button" disabled={loading} onClick={()=>setRevision(n=>n+1)}>Refresh registry</button></div>
 {loading&&<p role="status">Retrieving agent registry…</p>}{error&&<p className="chat-error" role="alert">{error}</p>}
 {registry&&<><div className="agent-metrics"><span><strong>{registry.agents.length}</strong> Registered profiles</span><span>Workflow engine: {registry.workflow_engine}</span></div><div className="agent-grid">{registry.agents.map(a=><button className="agent-tile" key={a.id} aria-pressed={selected===a.id} onClick={()=>setSelected(a.id)}><svg viewBox="0 0 24 24" aria-hidden="true"><path d={signatures[a.id]||'M4 4H20V20H4Z M8 12H16'} fill="none" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round"/></svg><small>{a.id.toUpperCase()}</small><strong>{a.name}</strong><p>{a.description}</p><span className="agent-status">{a.status==='ready_for_chat'?'Ready for chat':a.status}</span></button>)}</div>{!registry.agents.length&&<p>No profiles returned.</p>}{agent&&<section className="agent-detail" aria-label="Selected agent"><h2>{agent.name}</h2><p>{agent.description}</p><p>Registry status: {agent.status}. Live task activity is not reported by this endpoint. Chat routing is automatic; selecting this profile does not force agent assignment.</p></section>}</>}
 <p className="local-note">Registry availability does not confirm model connectivity, tool permissions or background execution.</p></div>;
}
