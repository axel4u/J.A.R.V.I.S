import {backendUrl} from './backendUrl';
import {developerRequest} from './developer';
export type Evidence={label:string;content:string};
export type Finding={claim:string;evidence_id:number;quote:string};
export type ResearchResult={findings:Finding[];limitations:string;sources:{id:number;label:string}[];verification:'quote_match_only';web_search_performed:false};
export async function analyzeEvidence(question:string,evidence:Evidence[],signal:AbortSignal):Promise<ResearchResult>{
 const v=await developerRequest('/research/evidence',signal,{question,evidence,cloud_consent:true});
 if(v.verification!=='quote_match_only'||v.web_search_performed!==false||typeof v.limitations!=='string'||!Array.isArray(v.findings)||v.findings.length>12||!Array.isArray(v.sources)||v.sources.length!==evidence.length)throw new Error('Unexpected research response');
 if(!v.sources.every((s,i)=>s&&s.id===i+1&&s.label===evidence[i].label))throw new Error('Source mapping mismatch');
 if(!v.findings.every(f=>f&&typeof f.claim==='string'&&f.claim.trim()&&Number.isInteger(f.evidence_id)&&f.evidence_id>=1&&f.evidence_id<=evidence.length&&typeof f.quote==='string'&&f.quote.trim()&&evidence[f.evidence_id-1].content.includes(f.quote)))throw new Error('Unmatched evidence quotation');
 return {findings:v.findings,limitations:v.limitations,sources:v.sources,verification:'quote_match_only',web_search_performed:false};
}
