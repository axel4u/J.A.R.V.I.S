import {voiceLifecycle} from '../services/voiceLifecycle';
import {Microphone} from './Microphone';
import {VoiceControls} from './VoiceControls';
import {useState,useRef,useEffect,type FormEvent} from 'react';
import {sendChat,type Provider,type Language} from '../services/chat';
import type {OrbState} from './NeuralOrb';
import type {Message,Session} from '../services/conversations';
import type {Preferences} from '../services/preferences';
export function ChatPanel({onState,conversation,onMessages,onNew,onBusy,preferences}:{onState:(s:OrbState)=>void;conversation:Session;onMessages:(id:string,m:Message[])=>void;onNew:()=>void;onBusy:(busy:boolean)=>void;preferences:Preferences}){
 const [messages,setMessages]=useState<Message[]>(conversation.messages);
 const [partial,setPartial]=useState('');
 const [draft,setDraft]=useState('');
 const [provider,setProvider]=useState<Provider>(preferences.provider);
 const [language,setLanguage]=useState<Language>(preferences.language);
 const [localOnly,setLocalOnly]=useState(preferences.localOnly);
 const [busy,setBusy]=useState(false);
 const [voiceBusy,setVoiceBusy]=useState(false);
 const [error,setError]=useState('');
 const session=useRef(conversation.id);
 const active=useRef<AbortController|null>(null);
 const lease=useRef<symbol|null>(null);
 const [wakeNotice,setWakeNotice]=useState(()=>new URLSearchParams(window.location.search).get('wake')==='1');
 useEffect(()=>{if(wakeNotice){const url=new URL(window.location.href);url.searchParams.delete('wake');window.history.replaceState(null,'',url);}},[wakeNotice]);
 useEffect(()=>()=>{active.current?.abort();active.current=null;if(lease.current)voiceLifecycle.release(lease.current);},[]);
 useEffect(()=>{const quick=()=>{setWakeNotice(true);document.getElementById('chat-draft')?.focus();};window.addEventListener('jarvis-quick-voice',quick);return()=>window.removeEventListener('jarvis-quick-voice',quick);},[]);
 async function submit(e:FormEvent<HTMLFormElement>){
 e.preventDefault();const text=draft.trim();if(!text||active.current||voiceBusy||localOnly)return;
 const token=voiceLifecycle.acquire('chat',()=>{});if(!token)return;lease.current=token;
 const controller=new AbortController();active.current=controller;
 const timeout=window.setTimeout(()=>controller.abort(),150000);
 setPartial('');setBusy(true);onBusy(true);setError('');setDraft('');const next:Message[]=[...messages,{role:'user' as const,text}].slice(-100);setMessages(next);onMessages(session.current,next);onState('thinking');
 try{const result=await sendChat(text,session.current,provider,localOnly,language,controller.signal,delta=>{if(active.current===controller)setPartial(old=>old+delta);});
 if(active.current!==controller)return;
 if(result.conversation_id!==session.current)throw new Error('Unexpected conversation ID');const updated:Message[]=[...next,{role:'assistant' as const,text:result.reply,meta:result.agent+' · '+result.provider+(result.approval_required?' · Approval required; no action executed':'')}].slice(-100);setMessages(updated);onMessages(session.current,updated);onState(result.approval_required?'approval':'idle');
 }catch(err){if(active.current!==controller)return;setError(controller.signal.aborted?'Request stopped or timed out. The server may still be processing it.':err instanceof Error?err.message:'Request failed.');onState('error');}
 finally{window.clearTimeout(timeout);if(active.current===controller){active.current=null;setPartial('');voiceLifecycle.release(token);lease.current=null;setBusy(false);onBusy(false);}}
 }
 return <div className="chat-panel">{wakeNotice&&<p role="status">Wake handoff requested. Select Start microphone to record; nothing is submitted automatically. <button type="button" onClick={()=>setWakeNotice(false)}>Dismiss</button></p>}<div className="chat-options"><label>Provider <select value={provider} disabled={localOnly||busy} onChange={e=>setProvider(e.target.value as Provider)}><option value="auto">Automatic</option><option value="groq">Groq</option><option value="gemini">Gemini</option></select></label><label>Language <select value={language} disabled={busy||voiceBusy} onChange={e=>setLanguage(e.target.value as Language)}>{['auto','english','hindi','bengali'].map(l=><option key={l}>{l}</option>)}</select></label><label><input type="checkbox" checked={localOnly} disabled={busy||voiceBusy} onChange={e=>setLocalOnly(e.target.checked)}/> Block cloud requests</label></div>
 <div className="chat-transcript" role="log" aria-label="Conversation">{messages.map((m,i)=><article key={i} className={'chat-message '+m.role}><small>{m.role==='user'?'YOU':'JARVIS'} {m.meta&&' / '+m.meta}</small><div style={{whiteSpace:'pre-wrap'}}>{m.meta?.endsWith(' · live_search')?m.text.split(/(https:\/\/[^\s<>"']+)/g).map((part,index)=>{if(index%2===0)return part;try{const u=new URL(part);if(u.protocol==='https:'&&!u.username&&!u.password)return <a key={index} href={u.href} target="_blank" rel="noopener noreferrer">{part}</a>;}catch{}return part;}):m.text}</div></article>)}{busy&&partial&&<article className="chat-message assistant"><small>JARVIS / LIVE</small><div>{partial}</div></article>}{busy&&!partial&&<p role="status">Processing request…</p>}</div>
 {error&&<p role="alert" className="chat-error">{error}</p>}
 <form className="command-input" onSubmit={submit}><label className="sr-only" htmlFor="chat-draft">Message</label><input id="chat-draft" value={draft} maxLength={8000} onChange={e=>setDraft(e.target.value)} placeholder="Ask JARVIS anything…"/><button type="submit" disabled={busy||voiceBusy||localOnly||!draft.trim()} aria-label="Send message">↑</button></form>
 <Microphone disabled={busy||localOnly} language={language} onText={text=>setDraft(old=>(old?old+' '+text:text).slice(0,8000))} onState={onState} onBusy={value=>{setVoiceBusy(value);onBusy(value);}}/><VoiceControls blockCloud={localOnly} text={messages.filter(m=>m.role==='assistant').at(-1)?.text||''} busy={busy||voiceBusy} onState={onState}/><div className="chat-actions"><button className="quiet-button" disabled={!busy} onClick={()=>active.current?.abort()}>Stop waiting</button><button className="quiet-button" disabled={busy||voiceBusy} onClick={()=>{onNew();onState('idle');}}>New conversation</button></div><small className="local-note">Uncheck Block cloud requests to permit cloud chat. If the server enables internet retrieval, live queries may also be sent to search or weather services and selected excerpts to Groq. Do not include secrets. New conversation does not delete server history.</small></div>;
}
