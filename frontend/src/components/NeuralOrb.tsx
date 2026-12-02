import {useEffect,useRef} from 'react';
import {renderEnergy,type EnergyState} from './neuralRenderer';
export type OrbState=EnergyState;
const labels:Record<OrbState,string>={idle:'How can I help you?',listening:'Listening',thinking:'Processing',speaking:'Responding',approval:'Approval required',error:'Connection interrupted'};
export function NeuralOrb({state,motion=true}:{state:OrbState;motion?:boolean}){
 const canvas=useRef<HTMLCanvasElement>(null);
 useEffect(()=>{
  const el=canvas.current;if(!el)return;
  const ctx=el.getContext('2d');if(!ctx)return;
  const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
  let frame=0,visible=true,disposed=false,lastDraw=-Infinity;
  const stop=()=>{cancelAnimationFrame(frame);frame=0;};
  const draw=(time:number)=>{
   frame=0;if(disposed)return;
   if(motion&&!reduced.matches&&time-lastDraw<1000/(state==='idle'?12:24)-1){if(visible&&!document.hidden)frame=requestAnimationFrame(draw);return;}lastDraw=time;
   const w=el.clientWidth,h=el.clientHeight,dpr=Math.min(window.devicePixelRatio||1,1.5);
   if(w&&h){if(el.width!==Math.round(w*dpr)||el.height!==Math.round(h*dpr)){el.width=Math.round(w*dpr);el.height=Math.round(h*dpr);}
   ctx.setTransform(dpr,0,0,dpr,0,0);renderEnergy(ctx,w,h,!motion||reduced.matches?0:time,state);}
   if(visible&&!document.hidden&&motion&&!reduced.matches)frame=requestAnimationFrame(draw);
  };
  const restart=()=>{stop();lastDraw=-Infinity;if(visible&&!document.hidden)frame=requestAnimationFrame(draw);};
  const observer=new IntersectionObserver(entries=>{visible=entries[0]?.isIntersecting??false;restart();});
  const resize=new ResizeObserver(restart);
  observer.observe(el);resize.observe(el);reduced.addEventListener('change',restart);document.addEventListener('visibilitychange',restart);restart();
  return ()=>{disposed=true;stop();observer.disconnect();resize.disconnect();reduced.removeEventListener('change',restart);document.removeEventListener('visibilitychange',restart);};
 },[state,motion]);
 return <div className={'orb cinematic-orb orb--'+state+(!motion?' orb-static':'')}><div className="orb-halo" aria-hidden="true"/><div className="orb-ring" aria-hidden="true"/><div className="orb-inner"><canvas ref={canvas} aria-hidden="true"/><span role="status">{labels[state]}</span></div></div>;
}
