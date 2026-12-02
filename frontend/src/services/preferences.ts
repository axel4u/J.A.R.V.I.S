import type {Provider,Language} from './chat';
export type Preferences={provider:Provider;language:Language;localOnly:boolean;motion:boolean;orbSize:'compact'|'standard'|'large'};
export const defaults:Preferences={provider:'auto',language:'auto',localOnly:true,motion:true,orbSize:'standard'};
export function readPreferences():Preferences{try{const v=JSON.parse(localStorage.getItem('jarvis.preferences.v1')||'null');if(!v)return {...defaults};return {provider:['auto','ollama','openai'].includes(v.provider)?v.provider:'auto',language:['auto','english','hindi','bengali'].includes(v.language)?v.language:'auto',localOnly:v.localOnly!==false,motion:v.motion!==false,orbSize:['compact','standard','large'].includes(v.orbSize)?v.orbSize:'standard'};}catch{return {...defaults};}}
export function savePreferences(v:Preferences){localStorage.setItem('jarvis.preferences.v1',JSON.stringify(v));}
