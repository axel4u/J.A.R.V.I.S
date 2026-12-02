import {backendUrl} from './backendUrl';
export type Provider='auto'|'openai'|'ollama';
export type Language='auto'|'english'|'hindi'|'bengali';
export interface ChatReply {conversation_id:string;reply:string;agent:string;provider:string;approval_required:boolean;execution_status:string}
export async function sendChat(message:string,conversationId:string,provider:Provider,localOnly:boolean,language:Language,signal:AbortSignal):Promise<ChatReply>{
 const response=await fetch(backendUrl('/api/v1/chat'),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message,conversation_id:conversationId,mode:'chat',provider:localOnly?'ollama':provider,local_only:localOnly,response_language:language}),signal});
 if(!response.ok)throw new Error('Backend returned HTTP '+response.status+'. Check the local API and model configuration.');
 const data=await response.json();
 if(!data||typeof data.reply!=='string'||typeof data.conversation_id!=='string'||typeof data.agent!=='string'||typeof data.provider!=='string'||typeof data.approval_required!=='boolean'||typeof data.execution_status!=='string')throw new Error('Unexpected backend response.');
 return data;
}
