import {useEffect,useState} from 'react';
import {NeuralOrb} from './NeuralOrb';
const stages=['Initializing visual interface','Calibrating neural visualization','Preparing command center'];
export function Startup({onComplete}:{onComplete:()=>void}){
 const [step,setStep]=useState(0);
 useEffect(()=>{
   if(window.matchMedia('(prefers-reduced-motion: reduce)').matches){onComplete();return;}
   const timers=[window.setTimeout(()=>setStep(1),650),window.setTimeout(()=>setStep(2),1300),window.setTimeout(onComplete,2100)];
   return ()=>timers.forEach(t=>window.clearTimeout(t));
 },[onComplete]);
 return <section className="startup" aria-label="Interface introduction">
   <div className="startup-brand">J.A.R.V.I.S.<small>NEURAL INTERFACE / INITIALIZATION</small></div>
   <div className="startup-core"><NeuralOrb state="thinking"/></div>
   <div className="startup-status" role="status">{stages[step]}</div>
   <div className="startup-track" aria-hidden="true"><div style={{width:((step+1)/stages.length*100)+'%'}}/></div>
   <p className="startup-note">Visual initialization only · Backend status not checked</p>
   <button className="startup-skip" onClick={onComplete}>Skip introduction</button>
 </section>;
}
