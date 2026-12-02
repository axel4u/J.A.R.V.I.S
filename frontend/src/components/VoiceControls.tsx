import {voiceLifecycle} from '../services/voiceLifecycle';
import {useEffect,useState,useRef} from 'react';
import type {OrbState} from './NeuralOrb';
import {speechParts,localVoice,type VoiceLanguage} from '../services/voiceLanguage';
export function VoiceControls({text,busy,onState}:{text:string;busy:boolean;onState:(state:OrbState)=>void}){
 const [speaking,setSpeaking]=useState(false),[error,setError]=useState('');
 const [language,setLanguage]=useState<VoiceLanguage>('auto');
 const active=useRef<symbol|null>(null);
 function clear(){if(active.current)voiceLifecycle.release(active.current);active.current=null;}
 const supported=typeof window!=='undefined'&&'speechSynthesis' in window;
 function stop(){clear();if(supported)window.speechSynthesis.cancel();setSpeaking(false);onState('idle');}
 useEffect(()=>()=>{if(active.current){clear();window.speechSynthesis.cancel();}},[]);
 useEffect(()=>{if(busy&&active.current){clear();window.speechSynthesis.cancel();setSpeaking(false);}},[busy]);
 useEffect(()=>{const suspend=()=>{if(active.current)stop();};const visibility=()=>{if(document.hidden)suspend();};window.addEventListener('jarvis-suspend',suspend);document.addEventListener('visibilitychange',visibility);return()=>{window.removeEventListener('jarvis-suspend',suspend);document.removeEventListener('visibilitychange',visibility);};},[]);
 function play(){
  if(!supported||busy||!text||active.current)return;
  const parts=speechParts(text,language),voices=window.speechSynthesis.getVoices();
  const queue=parts.map(part=>({part,voice:localVoice(voices,part.language)}));
  const missing=[...new Set(queue.filter(x=>!x.voice).map(x=>x.part.language))];
  if(missing.length){setError('Missing local speech voices: '+missing.join(', ')+'. Install matching voices or select a pronunciation language. No remote fallback.');return;}
  if(!queue.length)return;
  const token=voiceLifecycle.acquire('speech',stop);if(!token)return;active.current=token;setError('');setSpeaking(true);onState('speaking');
  function finish(failed:boolean){if(active.current!==token)return;clear();setSpeaking(false);onState(failed?'error':'idle');if(failed)setError('Speech playback failed.');}
  function next(index:number){
   if(active.current!==token)return;
   if(index===queue.length){finish(false);return;}
   const {part,voice}=queue[index];if(!voice){finish(true);return;}
   const utterance=new SpeechSynthesisUtterance(part.text);utterance.voice=voice;utterance.lang=voice.lang;
   utterance.onend=()=>next(index+1);utterance.onerror=()=>finish(true);
   try{window.speechSynthesis.speak(utterance);}catch{finish(true);}
  }
  next(0);
 }
 return <div className="chat-actions"><label>Speech language <select value={language} disabled={busy||speaking} onChange={e=>setLanguage(e.target.value as VoiceLanguage)}><option value="auto">Automatic (script)</option><option value="en">English</option><option value="hi">Hindi</option><option value="bn">Bengali</option></select></label><button type="button" className="quiet-button" disabled={!supported||busy||speaking||!text} onClick={play}>Read latest reply</button><button type="button" className="quiet-button" disabled={!speaking} onClick={stop}>Stop speech</button><small role="status">{error||(!supported?'Speech playback unavailable':speaking?'Speaking…':'Local voices only · manual playback')}</small></div>;
}
