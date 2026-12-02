export type VoiceOperation='capture'|'speech'|'chat';
export class VoiceLifecycle {
 private current:{kind:VoiceOperation;token:symbol;cancel:()=>void}|null=null;
 acquire(kind:VoiceOperation,cancel:()=>void):symbol|null{
  if(this.current){
   if(this.current.kind!=='speech'||kind==='speech')return null;
   const previous=this.current;this.current=null;previous.cancel();
  }
  const token=Symbol(kind);this.current={kind,token,cancel};return token;
 }
 release(token:symbol){if(this.current?.token===token)this.current=null;}
 get operation(){return this.current?.kind??null;}
}
export const voiceLifecycle=new VoiceLifecycle();
