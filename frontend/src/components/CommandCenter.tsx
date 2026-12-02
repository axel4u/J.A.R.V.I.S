import {useState, type FormEvent} from 'react';
import {NeuralOrb, type OrbState} from './NeuralOrb';
const modules=['Command center','Conversations','Agents','Tasks','Approvals','Developer','Research','Settings'] as const;
type Module=typeof modules[number];
const states:OrbState[]=['idle','listening','thinking','speaking','approval','error'];
export function CommandCenter({onReplay}:{onReplay:()=>void}){
 const [active,setActive]=useState<Module>('Command center');
 const [state,setState]=useState<OrbState>('idle');
 const [command,setCommand]=useState('');
 const [history,setHistory]=useState<string[]>([]);
 const submit=(e:FormEvent<HTMLFormElement>)=>{e.preventDefault();const value=command.trim();if(!value)return;setHistory(h=>[value,...h].slice(0,20));setCommand('');};
 return <main className="command-shell">
 <header className="command-header"><div className="wordmark">J.A.R.V.I.S<span>PERSONAL INTELLIGENCE SYSTEM</span></div><div className="connection"><i/> LOCAL PREVIEW · API NOT CONNECTED</div><button className="quiet-button" onClick={onReplay}>Replay intro</button></header>
 <div className="command-layout">
 <nav className="command-nav" aria-label="Workspaces"><div className="section-label">WORKSPACES</div>{modules.map((m,i)=><button key={m} aria-current={active===m?'page':undefined} onClick={()=>setActive(m)}><span className="nav-index">{String(i+1).padStart(2,'0')}</span>{m}</button>)}<div className="nav-bottom">INTERFACE / 0.1<br/>LOCAL DEVELOPMENT</div></nav>
 <section className="command-main" aria-label={active}>
 {active==='Command center'?<><div className="section-label">01 / NEURAL INTERFACE</div><div className="command-orb"><NeuralOrb state={state}/></div><h1>At your command.</h1><p>What would you like to work on?</p><form className="command-input" onSubmit={submit}><label className="sr-only" htmlFor="command">Enter a command</label><input id="command" value={command} maxLength={8000} onChange={e=>setCommand(e.target.value)} placeholder="Ask JARVIS anything…"/><button disabled={!command.trim()} type="submit" aria-label="Save command locally">↑</button></form><small className="local-note">Preview only · Commands are stored in this session, not executed.</small><details className="state-preview"><summary>Preview neural states</summary><div className="controls">{states.map(s=><button key={s} aria-pressed={s===state} onClick={()=>setState(s)}>{s}</button>)}</div></details></>:<><div className="section-label">WORKSPACE / {active.toUpperCase()}</div><h1>{active}</h1><p>{active==='Conversations'?'Commands entered during this preview session.':'This workspace is reserved for a later implementation sprint.'}</p>{active==='Conversations'&&<div className="workspace-history">{history.length?history.map((h,i)=><p key={i}>{h}</p>):<p>No commands yet.</p>}</div>}<button className="quiet-button" onClick={()=>setActive('Command center')}>Return to command center</button></>}
 </section>
 <aside className="command-inspector" aria-label="Session information"><div className="section-label">SYSTEM STATUS</div><dl><div><dt>Interface</dt><dd>Local preview</dd></div><div><dt>Backend</dt><dd>Not connected</dd></div><div><dt>Microphone</dt><dd>Inactive</dd></div><div><dt>Agent activity</dt><dd>Not available</dd></div></dl><div className="section-label">SESSION ACTIVITY</div><div aria-live="polite" className="session-activity">{history.length?history.slice(0,5).map((h,i)=><div key={i}><small>LOCAL COMMAND</small><p>{h}</p></div>):<p>No commands entered.</p>}</div><button className="quiet-button" disabled={!history.length} onClick={()=>setHistory([])}>Clear session activity</button></aside>
 </div><footer className="command-footer"><span>J.A.R.V.I.S. / COMMAND CENTER</span><span>DESIGN PREVIEW · NO EXTERNAL ACTIONS</span></footer></main>;
}
