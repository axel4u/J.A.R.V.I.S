export type VoiceLanguage='auto'|'en'|'hi'|'bn';
export type SpeechPart={text:string;language:Exclude<VoiceLanguage,'auto'>};
export function speechParts(text:string,mode:VoiceLanguage):SpeechPart[]{
 const input=text.slice(0,4000);
 if(mode!=='auto')return input.trim()?[{text:input,language:mode}]:[];
 const parts:SpeechPart[]=[];
 let language:SpeechPart['language']='en',buffer='';
 for(const char of input){
  const next:SpeechPart['language']=/[\u0980-\u09ff]/u.test(char)?'bn':/[\u0900-\u097f]/u.test(char)?'hi':/[A-Za-z]/.test(char)?'en':language;
  if(next!==language){if(buffer.trim())parts.push({text:buffer,language});buffer='';language=next;}
  buffer+=char;
 }
 if(buffer.trim())parts.push({text:buffer,language});
 return parts;
}
export function localVoice(voices:SpeechSynthesisVoice[],language:SpeechPart['language']){
 return voices.find(v=>v.localService&&v.lang.toLowerCase().split(/[-_]/)[0]===language);
}
