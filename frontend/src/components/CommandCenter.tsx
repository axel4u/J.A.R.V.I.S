import {useState,useEffect,useRef,lazy,Suspense} from 'react';
import {NeuralOrb, type OrbState} from './NeuralOrb';
import {ChatPanel} from './ChatPanel';
const AgentDeck=lazy(()=>import('./AgentDeck').then(m=>({default:m.AgentDeck})));
const TaskDeck=lazy(()=>import('./TaskDeck').then(m=>({default:m.TaskDeck})));
import {useTaskEvents} from '../services/taskEvents';
const ApprovalDeck=lazy(()=>import('./ApprovalDeck').then(m=>({default:m.ApprovalDeck})));
const DeveloperDeck=lazy(()=>import('./DeveloperDeck').then(m=>({default:m.DeveloperDeck})));
const ResearchDeck=lazy(()=>import('./ResearchDeck').then(m=>({default:m.ResearchDeck})));
const ConversationDeck=lazy(()=>import('./ConversationDeck').then(m=>({default:m.ConversationDeck})));
import {readArchive,saveArchive,type Message,type Session} from '../services/conversations';
const SettingsDeck=lazy(()=>import('./SettingsDeck').then(m=>({default:m.SettingsDeck})));
import {readPreferences,savePreferences,type Preferences} from '../services/preferences';
const modules=['Command center','Conversations','Agents','Tasks','Approvals','Developer','Research','Settings'] as const;
type Module=typeof modules[number];
const states:OrbState[]=['idle','listening','thinking','speaking','approval','error'];
export function CommandCenter({onReplay}:{onReplay:()=>void}){
 const {events,connection}=useTaskEvents();
 const [active,setActive]=useState<Module>('Command center');
 const [navOpen,setNavOpen]=useState(false);
 const mainRef=useRef<HTMLElement>(null);
 const navToggle=useRef<HTMLButtonElement>(null);
 function navigate(m:Module){setActive(m);setNavOpen(false);requestAnimationFrame(()=>mainRef.current?.focus());}
 const [preferences,setPreferences]=useState(readPreferences);
 const [preferenceError,setPreferenceError]=useState('');
 function changePreferences(p:Preferences){setPreferences(p);try{savePreferences(p);setPreferenceError('');}catch{setPreferenceError('Preferences could not be saved to browser storage.');}}
 const [sessions,setSessions]=useState(readArchive);
 const [sessionId,setSessionId]=useState(()=>sessions[0]?.id||crypto.randomUUID());
 const [chatBusy,setChatBusy]=useState(false);
 const [storageError,setStorageError]=useState('');
 useEffect(()=>{try{saveArchive(sessions);setStorageError('');}catch{setStorageError('Browser archive could not be saved. Changes may be lost on reload.');}},[sessions]);
 const conversation:Session=sessions.find(s=>s.id===sessionId)||{id:sessionId,updated:0,messages:[]};
 function updateMessages(id:string,messages:Message[]){setSessions(old=>[{id,updated:Date.now(),messages:messages.slice(-100)},...old.filter(s=>s.id!==id)].slice(0,30));}
 function removeSession(id:string){setSessions(old=>old.filter(s=>s.id!==id));if(id===sessionId)setSessionId(crypto.randomUUID());}
 const [state,setState]=useState<OrbState>('idle');
 return <div className="command-shell"><a className="skip-link" href="#workspace-main">Skip to workspace</a>
 <header className="command-header"><div className="wordmark">J.A.R.V.I.S<span>PERSONAL INTELLIGENCE SYSTEM</span></div><div className="connection"><i/> LOCAL INTERFACE · WS {connection.toUpperCase()}</div><button className="quiet-button" disabled={chatBusy} onClick={onReplay}>Replay intro</button></header>
 <button ref={navToggle} className="mobile-nav-toggle quiet-button" aria-expanded={navOpen} aria-controls="workspace-nav" onClick={()=>setNavOpen(v=>!v)}>Workspaces · {active} {navOpen?"−":"+"}</button><div className="command-layout">
 <nav id="workspace-nav" className={"command-nav"+(navOpen?" nav-open":"")} aria-label="Workspaces" onKeyDown={e=>{if(e.key==="Escape"&&navOpen){setNavOpen(false);navToggle.current?.focus();}}}><div className="section-label">WORKSPACES</div>{modules.map((m,i)=><button key={m} aria-current={active===m?'page':undefined} disabled={chatBusy&&m!==active} onClick={()=>navigate(m)}><span className="nav-index">{String(i+1).padStart(2,'0')}</span>{m}</button>)}<div className="nav-bottom">INTERFACE / 0.1<br/>LOCAL DEVELOPMENT</div></nav>
 <main id="workspace-main" ref={mainRef} tabIndex={-1} className="command-main" aria-label={active}>{preferenceError&&<p role="alert">{preferenceError}</p>}{storageError&&<p role="alert" className="chat-error">{storageError}</p>}
 <Suspense fallback={<p role="status">Loading workspace…</p>}>{active==='Command center'?<><div className="section-label">01 / NEURAL INTERFACE</div><div className={'command-orb orb-size-'+preferences.orbSize}><NeuralOrb state={state} motion={preferences.motion}/></div><h1>At your command.</h1><p>What would you like to work on?</p><ChatPanel preferences={preferences} key={sessionId} conversation={conversation} onMessages={updateMessages} onNew={()=>setSessionId(crypto.randomUUID())} onBusy={setChatBusy} onState={setState}/><details className="state-preview"><summary>Preview neural states</summary><div className="controls">{states.map(s=><button key={s} aria-pressed={s===state} onClick={()=>setState(s)}>{s}</button>)}</div></details></>:active==='Agents'?<AgentDeck/>:active==='Tasks'?<TaskDeck events={events} connection={connection}/>:active==='Approvals'?<ApprovalDeck/>:active==='Developer'?<DeveloperDeck/>:active==='Research'?<ResearchDeck/>:active==='Conversations'?<ConversationDeck sessions={sessions} onOpen={id=>{setSessionId(id);setState('idle');navigate('Command center');}} onRemove={removeSession}/>:active==='Settings'?<SettingsDeck preferences={preferences} onChange={changePreferences} connection={connection}/>:<><div className="section-label">WORKSPACE / {active.toUpperCase()}</div><h1>{active}</h1><p>{active==='Conversations'?'Conversation archive will be added in a later sprint.':'This workspace is reserved for a later implementation sprint.'}</p><button className="quiet-button" onClick={()=>setActive('Command center')}>Return to command center</button></>}
 </Suspense></main>
 <aside className="command-inspector" aria-label="Session information"><div className="section-label">SYSTEM STATUS</div><dl><div><dt>Interface</dt><dd>Local preview</dd></div><div><dt>Backend</dt><dd>Not independently checked</dd></div><div><dt>Microphone</dt><dd>Inactive</dd></div><div><dt>Agent activity</dt><dd>See Tasks workspace</dd></div></dl><div className="section-label">SESSION ACTIVITY</div><div className="session-activity"><p>{events.length} events received on this connection.</p></div></aside>
 </div><footer className="command-footer"><span>J.A.R.V.I.S. / COMMAND CENTER</span><span>LOCAL DEVELOPMENT · CHAT API</span></footer></div>;
}
