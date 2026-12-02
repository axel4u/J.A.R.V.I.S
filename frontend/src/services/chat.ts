import {backendUrl} from './backendUrl';
export type Provider='auto'|'groq'|'gemini';
export type Language='auto'|'english'|'hindi'|'bengali';
export interface ChatReply {conversation_id:string;reply:string;agent:string;provider:string;approval_required:boolean;execution_status:string}
export async function sendChat(message:string,conversationId:string,provider:Provider,localOnly:boolean,language:Language,signal:AbortSignal,onDelta?:(text:string)=>void):Promise<ChatReply>{
 const streaming=provider==='groq'&&!localOnly&&!!onDelta;
 const response=await fetch(backendUrl(streaming?'/api/v1/chat/stream':'/api/v1/chat'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,conversation_id:conversationId,mode:'chat',provider,local_only:localOnly,response_language:language}),signal});
 if(!response.ok)throw new Error('Backend returned HTTP '+response.status+'. Check the local API and model configuration.');
 let data;
 if(streaming){
  if(!response.body)throw new Error('Streaming unavailable');
  const reader=response.body.getReader(),decoder=new TextDecoder();let pending='',total=0,done=false;
  try{while(!done){const chunk=await reader.read();if(chunk.done)break;pending+=decoder.decode(chunk.value,{stream:true});if(pending.length>131072)throw new Error('Stream frame too large');
   let index:number;while((index=pending.indexOf('\n'))>=0){const line=pending.slice(0,index);pending=pending.slice(index+1);if(!line.trim())continue;const event=JSON.parse(line);
    if(event.type==='delta'&&typeof event.text==='string'){total+=event.text.length;if(total>32000)throw new Error('Stream too large');onDelta?.(event.text);}
    else if(event.type==='done'){data=event.result;done=true;break;}
    else throw new Error('Cloud stream interrupted');
   }
  }}finally{await reader.cancel().catch(()=>{});reader.releaseLock();}
  if(!done)throw new Error('Incomplete cloud stream');
 }else data=await response.json();
 if(!data||typeof data.reply!=='string'||typeof data.conversation_id!=='string'||typeof data.agent!=='string'||typeof data.provider!=='string'||typeof data.approval_required!=='boolean'||typeof data.execution_status!=='string')throw new Error('Unexpected backend response.');
 return data;
}
