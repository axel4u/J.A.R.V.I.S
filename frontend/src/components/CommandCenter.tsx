import {useState,useEffect} from 'react';
import {NeuralOrb, type OrbState} from './NeuralOrb';
import {ChatPanel} from './ChatPanel';
import {AgentDeck} from './AgentDeck';
import {TaskDeck} from './TaskDeck';
import {useTaskEvents} from '../services/taskEvents';
import {ApprovalDeck} from './ApprovalDeck';
import {DeveloperDeck} from './DeveloperDeck';
import {ResearchDeck} from './ResearchDeck';
import {ConversationDeck} from './ConversationDeck';
import {readArchive,saveArchive,type Message,type Session} from '../services/conversations';
import {SettingsDeck} from './SettingsDeck';
import {readPreferences,savePreferences,type Preferences} from '../services/preferences';
const modules=['Command center','Conversations','Agents','Tasks','Approvals','Developer','Research','Settings'] as const;
type Module=typeof modules[number];
const states:OrbState[]=['idle','listening','thinking','speaking','approval','error'];
export function CommandCenter({onReplay}:{onReplay:()=>void}){
 const {events,connection}=useTaskEvents();
 const [active,setActive]=useState<Module>('Command center');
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
 return <main className="command-shell">
 <header className="command-header"><div className="wordmark">J.A.R.V.I.S<span>PERSONAL INTELLIGENCE SYSTEM</span></div><div className="connection"><i/> LOCAL INTERFACE · WS {connection.toUpperCase()}</div><button className="quiet-button" disabled={chatBusy} onClick={onReplay}>Replay intro</button></header>
 <div className="command-layout">
 <nav className="command-nav" aria-label="Workspaces"><div className="section-label">WORKSPACES</div>{modules.map((m,i)=><button key={m} aria-current={active===m?'page':undefined} disabled={chatBusy&&m!==active} onClick={()=>setActive(m)}><span className="nav-index">{String(i+1).padStart(2,'0')}</span>{m}</button>)}<div className="nav-bottom">INTERFACE / 0.1<br/>LOCAL DEVELOPMENT</div></nav>
 <section className="command-main" aria-label={active}>{preferenceError&&<p role="alert">{preferenceError}</p>}{storageError&&<p role="alert" className="chat-error">{storageError}</p>}
 {active==='Command center'?<><div className="section-label">01 / NEURAL INTERFACE</div><div className={'command-orb orb-size-'+preferences.orbSize}><NeuralOrb state={state} motion={preferences.motion}/></div><h1>At your command.</h1><p>What would you like to work on?</p><ChatPanel preferences={preferences} key={sessionId} conversation={conversation} onMessages={updateMessages} onNew={()=>setSessionId(crypto.randomUUID())} onBusy={setChatBusy} onState={setState}/><details className="state-preview"><summary>Preview neural states</summary><div className="controls">{states.map(s=><button key={s} aria-pressed={s===state} onClick={()=>setState(s)}>{s}</button>)}</div></details></>:active==='Agents'?<AgentDeck/>:active==='Tasks'?<TaskDeck events={events} connection={connection}/>:active==='Approvals'?<ApprovalDeck/>:active==='Developer'?<DeveloperDeck/>:active==='Research'?<ResearchDeck/>:active==='Conversations'?<ConversationDeck sessions={sessions} onOpen={id=>{setSessionId(id);setState('idle');setActive('Command center');}} onRemove={removeSession}/>:active==='Settings'?<SettingsDeck preferences={preferences} onChange={changePreferences} connection={connection}/>:<><div className="section-label">WORKSPACE / {active.toUpperCase()}</div><h1>{active}</h1><p>{active==='Conversations'?'Conversation archive will be added in a later sprint.':'This workspace is reserved for a later implementation sprint.'}</p><button className="quiet-button" onClick={()=>setActive('Command center')}>Return to command center</button></>}
 </section>
 <aside className="command-inspector" aria-label="Session information"><div className="section-label">SYSTEM STATUS</div><dl><div><dt>Interface</dt><dd>Local preview</dd></div><div><dt>Backend</dt><dd>Not independently checked</dd></div><div><dt>Microphone</dt><dd>Inactive</dd></div><div><dt>Agent activity</dt><dd>See Tasks workspace</dd></div></dl><div className="section-label">SESSION ACTIVITY</div><div className="session-activity"><p>{events.length} events received on this connection.</p></div></aside>
 </div><footer className="command-footer"><span>J.A.R.V.I.S. / COMMAND CENTER</span><span>LOCAL DEVELOPMENT · CHAT API</span></footer></main>;
}
