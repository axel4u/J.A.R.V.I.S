import {voiceLifecycle} from '../services/voiceLifecycle';
import {audioMeter,createMeter,resetMeter} from '../services/audioMeter';
import {useEffect,useRef,useState} from 'react';
import {encodeWav,transcribeAudio,MAX_SECONDS} from '../services/audio';
import type {OrbState} from './NeuralOrb';
type Capture={stream:MediaStream;context:AudioContext;source:MediaStreamAudioSourceNode;node:ScriptProcessorNode;analyser:AnalyserNode;meterTimer:number;chunks:Float32Array[];count:number;timer:number;start:number};
export function Microphone({disabled,language,onText,onState,onBusy}:{disabled:boolean;language:string;onText:(text:string)=>void;onState:(state:OrbState)=>void;onBusy:(busy:boolean)=>void}){
 const [phase,setPhase]=useState<'idle'|'permission'|'recording'|'transcribing'>('idle');
 const [quiet,setQuiet]=useState(false);
 const [seconds,setSeconds]=useState(0),[error,setError]=useState('');
 const generation=useRef(0),capture=useRef<Capture|null>(null),request=useRef<AbortController|null>(null);
 const lease=useRef<symbol|null>(null);
 function unlock(){if(lease.current){voiceLifecycle.release(lease.current);lease.current=null;}}
 function release(){const c=capture.current;capture.current=null;if(!c)return null;clearInterval(c.timer);clearInterval(c.meterTimer);c.analyser.disconnect();resetMeter();c.node.onaudioprocess=null;c.node.disconnect();c.source.disconnect();c.stream.getTracks().forEach(t=>t.stop());void c.context.close().catch(()=>{});return c;}
 useEffect(()=>()=>{generation.current++;release();unlock();request.current?.abort();},[]);
 function cancel(){generation.current++;release();request.current?.abort();request.current=null;unlock();setPhase('idle');onBusy(false);onState('idle');setError('Recording discarded.');}
 useEffect(()=>{const suspend=()=>{if(lease.current)cancel();};const visibility=()=>{if(document.hidden)suspend();};window.addEventListener('jarvis-suspend',suspend);document.addEventListener('visibilitychange',visibility);return()=>{window.removeEventListener('jarvis-suspend',suspend);document.removeEventListener('visibilitychange',visibility);};},[]);
 async function finish(){
  const c=release();if(!c)return;
  const id=generation.current,controller=new AbortController();request.current=controller;
  setPhase('transcribing');onState('thinking');
  const timeout=window.setTimeout(()=>controller.abort(),120000);
  try{const samples=new Float32Array(c.count);let offset=0;for(const chunk of c.chunks){samples.set(chunk,offset);offset+=chunk.length;}c.chunks.length=0;
   const {text,language:detected}=await transcribeAudio(encodeWav(samples,c.context.sampleRate),language,controller.signal);
   if(id!==generation.current)return;if(text.trim()){onText(text);setError('Transcription language: '+detected+' · review before sending.');}else setError('No speech detected.');onState('idle');
  }catch(e){if(id===generation.current){setError(controller.signal.aborted?'Transcription stopped or timed out; the cloud request may already have been processed.':e instanceof Error?e.message:'Transcription failed');onState('error');}}
  finally{clearTimeout(timeout);if(id===generation.current){request.current=null;unlock();setPhase('idle');onBusy(false);}}
 }
 async function start(){
  if(disabled||phase!=='idle'||document.hidden)return;
  if(!window.confirm('Record up to 30 seconds and send the audio to Groq for transcription? Audio may be retained by the provider under its policies.'))return;
  if(!navigator.mediaDevices?.getUserMedia||!window.AudioContext){setError('Microphone requires a supported browser and secure context.');return;}
  const token=voiceLifecycle.acquire('capture',()=>{});if(!token)return;lease.current=token;
  const id=++generation.current;setError('');setSeconds(0);setQuiet(false);setPhase('permission');onBusy(true);
  let stream:MediaStream|undefined,context:AudioContext|undefined;
  try{stream=await navigator.mediaDevices.getUserMedia({audio:{channelCount:1},video:false});
   if(id!==generation.current){stream.getTracks().forEach(t=>t.stop());return;}
   context=new AudioContext();await context.resume();
   if(id!==generation.current){stream.getTracks().forEach(t=>t.stop());void context.close().catch(()=>{});return;}
   const source=context.createMediaStreamSource(stream),node=context.createScriptProcessor(4096,1,1);
   const analyser=context.createAnalyser(),sample=createMeter(analyser);
   const c:Capture={stream,context,source,node,analyser,meterTimer:0,chunks:[],count:0,timer:0,start:performance.now()};capture.current=c;
   node.onaudioprocess=e=>{e.outputBuffer.getChannelData(0).fill(0);if(capture.current!==c)return;const input=e.inputBuffer.getChannelData(0),remaining=Math.floor(c.context.sampleRate*MAX_SECONDS)-c.count;const chunk=input.slice(0,Math.max(0,remaining));c.chunks.push(chunk);c.count+=chunk.length;if(c.count>=c.context.sampleRate*MAX_SECONDS)void finish();};
   source.connect(analyser);analyser.connect(node);node.connect(context.destination);
   c.meterTimer=window.setInterval(()=>{if(capture.current===c&&!document.hidden)sample(performance.now());},50);
   c.timer=window.setInterval(()=>{const elapsed=(performance.now()-c.start)/1000;setQuiet(audioMeter.quiet);setSeconds(Math.min(MAX_SECONDS,Math.floor(elapsed)));if(elapsed>=MAX_SECONDS)void finish();},200);
   setPhase('recording');onState('listening');
  }catch(e){if(id===generation.current)release();stream?.getTracks().forEach(t=>t.stop());if(context&&context.state!=='closed')void context.close().catch(()=>{});if(id===generation.current){setError(e instanceof Error?e.message:'Microphone unavailable');unlock();setPhase('idle');onBusy(false);onState('error');}}
 }
 return <div className="chat-actions"><button type="button" className="quiet-button" disabled={disabled||phase!=='idle'} onClick={()=>void start()}>Start microphone</button><button type="button" className="quiet-button" disabled={phase!=='recording'} onClick={()=>void finish()}>Stop and transcribe</button><button type="button" className="quiet-button" disabled={phase==='idle'} onClick={cancel}>Cancel voice</button><small role="status">{error|| (phase==='recording'?'Recording '+seconds+' / 30 s'+(quiet?' · Quiet input':''):phase==='permission'?'Waiting for microphone permission':phase==='transcribing'?'Transcribing with Groq…':'Microphone off · audio goes to Groq; text requires review')}</small></div>;
}
