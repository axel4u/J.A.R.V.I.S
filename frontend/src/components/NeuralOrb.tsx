import { useEffect, useRef } from 'react';
export type OrbState = 'idle' | 'listening' | 'thinking' | 'speaking' | 'approval' | 'error';
const amplitude: Record<OrbState, number> = {idle:3,listening:18,thinking:12,speaking:28,approval:5,error:4};
const labels: Record<OrbState,string> = {idle:'How can I help you?',listening:'Listening',thinking:'Processing',speaking:'Responding',approval:'Approval required',error:'Connection interrupted'};
export function NeuralOrb({state}:{state:OrbState}) {
  const canvas = useRef<HTMLCanvasElement>(null);
  useEffect(()=>{
    const el=canvas.current; if(!el)return;
    const ctx=el.getContext('2d'); if(!ctx)return;
    const reduced=window.matchMedia('(prefers-reduced-motion: reduce)');
    let frame=0;
    const draw=(time:number)=>{
      const w=el.clientWidth,h=el.clientHeight,dpr=Math.min(window.devicePixelRatio||1,2);
      if(el.width!==Math.round(w*dpr)||el.height!==Math.round(h*dpr)){el.width=Math.round(w*dpr);el.height=Math.round(h*dpr);}
      ctx.setTransform(dpr,0,0,dpr,0,0);ctx.clearRect(0,0,w,h);
      const t=reduced.matches?0:time*.002;
      for(let j=0;j<18;j++){
        ctx.beginPath();ctx.strokeStyle='rgba(68,220,255,'+(0.12+j*.025)+')';ctx.lineWidth=.7;
        for(let x=0;x<=w;x+=2){const u=x/Math.max(w,1);const y=h/2+Math.pow(Math.sin(Math.PI*u),3)*Math.sin(u*22-t+j*.16)*Math.sin(u*8+t*.6+j*.13)*amplitude[state]*h/70;if(x===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);}
        ctx.stroke();
      }
      frame=requestAnimationFrame(draw);
    };
    frame=requestAnimationFrame(draw);
    return ()=>cancelAnimationFrame(frame);
  },[state]);
  return <div className={'orb orb--'+state}><div className="orb-ring"/><div className="orb-inner"><canvas ref={canvas} aria-hidden="true"/><span role="status">{labels[state]}</span></div></div>;
}
