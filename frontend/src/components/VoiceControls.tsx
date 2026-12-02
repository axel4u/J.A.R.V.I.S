import {useEffect,useState,useRef} from 'react';
import type {OrbState} from './NeuralOrb';
export function VoiceControls({text,busy,onState}:{text:string;busy:boolean;onState:(state:OrbState)=>void}){
 const [speaking,setSpeaking]=useState(false);
 const [error,setError]=useState('');
 const active=useRef<SpeechSynthesisUtterance|null>(null);
 const supported=typeof window!=='undefined'&&'speechSynthesis' in window;
 function stop(){active.current=null;if(supported)window.speechSynthesis.cancel();setSpeaking(false);onState('idle');}
 useEffect(()=>()=>{if(active.current){active.current=null;window.speechSynthesis.cancel();}},[]);
 useEffect(()=>{if(busy&&active.current){active.current=null;window.speechSynthesis.cancel();setSpeaking(false);}},[busy]);
 function play(){
  if(!supported||busy||!text||active.current)return;
  const voice=window.speechSynthesis.getVoices().find(v=>v.localService&&v.lang.toLowerCase().startsWith('en'));
  if(!voice){setError('No local English speech voice is available. Install a Windows speech voice and retry.');return;}
  const utterance=new SpeechSynthesisUtterance(text.slice(0,4000));utterance.voice=voice;utterance.lang=voice.lang;
  active.current=utterance;setError('');setSpeaking(true);onState('speaking');
  const finish=(failed:boolean)=>{if(active.current!==utterance)return;active.current=null;setSpeaking(false);onState(failed?'error':'idle');if(failed)setError('Speech playback failed.');};
  utterance.onend=()=>finish(false);utterance.onerror=()=>finish(true);
  try{window.speechSynthesis.speak(utterance);}catch{finish(true);}
 }
 return <div className="chat-actions"><button type="button" className="quiet-button" disabled={!supported||busy||speaking||!text} onClick={play}>Read latest reply</button><button type="button" className="quiet-button" disabled={!speaking} onClick={stop}>Stop speech</button><small role="status">{error||(!supported?'Speech playback unavailable':speaking?'Speaking…':'Local English voice · manual playback')}</small></div>;
}
