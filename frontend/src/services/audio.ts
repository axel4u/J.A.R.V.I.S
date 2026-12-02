import {backendUrl} from './backendUrl';
export const RATE=16000;
export const MAX_SECONDS=30;
export function encodeWav(samples:Float32Array,rate:number):ArrayBuffer{
 if(!Number.isFinite(rate)||rate<8000||rate>192000||!samples.length||samples.length>rate*MAX_SECONDS)throw new Error('Invalid recording length or sample rate');
 const n=Math.floor(samples.length*RATE/rate);
 if(!n)throw new Error('Recording too short');
 const buffer=new ArrayBuffer(44+n*2),v=new DataView(buffer);
 const tag=(offset:number,s:string)=>{for(let i=0;i<s.length;i++)v.setUint8(offset+i,s.charCodeAt(i));};
 tag(0,'RIFF');v.setUint32(4,36+n*2,true);tag(8,'WAVE');tag(12,'fmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,RATE,true);v.setUint32(28,RATE*2,true);v.setUint16(32,2,true);v.setUint16(34,16,true);tag(36,'data');v.setUint32(40,n*2,true);
 for(let i=0;i<n;i++){const a=Math.floor(i*rate/RATE),b=Math.min(samples.length,Math.max(a+1,Math.floor((i+1)*rate/RATE)));let sum=0;for(let j=a;j<b;j++)sum+=samples[j];const x=Math.max(-1,Math.min(1,sum/(b-a)));v.setInt16(44+i*2,x<0?x*32768:x*32767,true);}
 return buffer;
}
export async function transcribeAudio(wav:ArrayBuffer,language:string,signal:AbortSignal):Promise<{text:string;language:string}>{
 const response=await fetch(backendUrl('/api/v1/voice/transcribe?language='+encodeURIComponent(language)),{method:'POST',headers:{'Content-Type':'audio/wav','X-JARVIS-Cloud-Consent':'1'},body:wav,signal});
 if(!response.ok)throw new Error('Cloud transcription failed (HTTP '+response.status+'). Check voice configuration.');
 const data=await response.json();
 if(typeof data.language!=='string'||!/^[a-z]{2,3}$/.test(data.language)||typeof data.text!=='string'||data.text.length>8000||data.local_only!==false||data.provider!=='groq'||data.audio_persisted!==false)throw new Error('Invalid transcription response');
 return {text:data.text,language:data.language};
}
