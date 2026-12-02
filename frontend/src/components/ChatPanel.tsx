import {useState,useRef,useEffect,type FormEvent} from 'react';
import {sendChat,type Provider,type Language} from '../services/chat';
import type {OrbState} from './NeuralOrb';
type Message={role:'user'|'assistant';text:string;meta?:string};
export function ChatPanel({onState}:{onState:(s:OrbState)=>void}){
 const [messages,setMessages]=useState<Message[]>([]);
 const [draft,setDraft]=useState('');
 const [provider,setProvider]=useState<Provider>('auto');
 const [language,setLanguage]=useState<Language>('auto');
 const [localOnly,setLocalOnly]=useState(true);
 const [busy,setBusy]=useState(false);
 const [error,setError]=useState('');
 const session=useRef(crypto.randomUUID());
 const active=useRef<AbortController|null>(null);
 useEffect(()=>()=>{active.current?.abort();active.current=null;},[]);
 async function submit(e:FormEvent<HTMLFormElement>){
 e.preventDefault();const text=draft.trim();if(!text||active.current)return;
 const controller=new AbortController();active.current=controller;
 const timeout=window.setTimeout(()=>controller.abort(),150000);
 setBusy(true);setError('');setDraft('');setMessages(m=>[...m,{role:'user',text}]);onState('thinking');
 try{const result=await sendChat(text,session.current,provider,localOnly,language,controller.signal);
 if(active.current!==controller)return;
 session.current=result.conversation_id;setMessages(m=>[...m,{role:'assistant',text:result.reply,meta:result.agent+' · '+result.provider+(result.approval_required?' · Approval required; no action executed':'')}]);onState(result.approval_required?'approval':'idle');
 }catch(err){if(active.current!==controller)return;setError(controller.signal.aborted?'Request stopped or timed out. The server may still be processing it.':err instanceof Error?err.message:'Request failed.');onState('error');}
 finally{window.clearTimeout(timeout);if(active.current===controller){active.current=null;setBusy(false);}}
 }
 return <div className="chat-panel"><div className="chat-options"><label>Provider <select value={provider} disabled={localOnly||busy} onChange={e=>setProvider(e.target.value as Provider)}><option value="auto">Automatic</option><option value="ollama">Ollama</option><option value="openai">OpenAI</option></select></label><label>Language <select value={language} disabled={busy} onChange={e=>setLanguage(e.target.value as Language)}>{['auto','english','hindi','bengali'].map(l=><option key={l}>{l}</option>)}</select></label><label><input type="checkbox" checked={localOnly} disabled={busy} onChange={e=>setLocalOnly(e.target.checked)}/> Local only</label></div>
 <div className="chat-transcript" role="log" aria-label="Conversation">{messages.map((m,i)=><article key={i} className={'chat-message '+m.role}><small>{m.role==='user'?'YOU':'JARVIS'} {m.meta&&' / '+m.meta}</small><div>{m.text}</div></article>)}{busy&&<p role="status">Processing request…</p>}</div>
 {error&&<p role="alert" className="chat-error">{error}</p>}
 <form className="command-input" onSubmit={submit}><label className="sr-only" htmlFor="chat-draft">Message</label><input id="chat-draft" value={draft} maxLength={8000} onChange={e=>setDraft(e.target.value)} placeholder="Ask JARVIS anything…"/><button type="submit" disabled={busy||!draft.trim()} aria-label="Send message">↑</button></form>
 <div className="chat-actions"><button className="quiet-button" disabled={!busy} onClick={()=>active.current?.abort()}>Stop waiting</button><button className="quiet-button" disabled={busy} onClick={()=>{session.current=crypto.randomUUID();setMessages([]);setError('');onState('idle');}}>New conversation</button></div><small className="local-note">Local-only uses the configured Ollama endpoint. New conversation does not delete server history.</small></div>;
}
