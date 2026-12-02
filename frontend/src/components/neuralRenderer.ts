import {audioMeter} from '../services/audioMeter';
export type EnergyState='idle'|'listening'|'thinking'|'speaking'|'approval'|'error';
const profiles:Record<EnergyState,{amp:number;speed:number;color:string}>={idle:{amp:.16,speed:.45,color:'65,215,255'},listening:{amp:.55,speed:1,color:'65,215,255'},thinking:{amp:.42,speed:1.6,color:'100,155,255'},speaking:{amp:.8,speed:1.3,color:'65,215,255'},approval:{amp:.12,speed:.4,color:'255,190,95'},error:{amp:.08,speed:.3,color:'255,120,145'}};
export function renderEnergy(ctx:CanvasRenderingContext2D,w:number,h:number,time:number,state:EnergyState){
 const p=profiles[state],t=time*.001*p.speed;
 const live=state==='listening'&&audioMeter.active&&time!==0,level=live?audioMeter.level:0;
 const amp=live ? .08+.85*level : p.amp;
 ctx.clearRect(0,0,w,h);
 const cx=w/2,cy=h*.46,r=Math.min(w,h)*.43;
 if(r<=0)return;
 const glow=ctx.createRadialGradient(cx,cy,0,cx,cy,r);
 glow.addColorStop(0,'rgba('+p.color+',.27)');glow.addColorStop(.4,'rgba('+p.color+',.07)');glow.addColorStop(1,'rgba('+p.color+',0)');
 ctx.fillStyle=glow;ctx.fillRect(0,0,w,h);
 for(let j=0;j<28;j++){
  ctx.beginPath();ctx.strokeStyle='rgba('+p.color+','+(.08+j*.012)+')';ctx.lineWidth=.65;
  for(let i=0;i<=120;i++){
   const u=i/120,x=cx+(u-.5)*r*2.1;
   const envelope=Math.pow(Math.sin(Math.PI*u),2.4);
   const crest=Math.exp(-Math.pow((u-.39)*12,2))*.8+Math.exp(-Math.pow((u-.65)*8,2))*.45;
   const y=cy+r*amp*envelope*crest*Math.sin(u*21-t*2+j*.19)*Math.cos(j*.13+u*5+t);
   if(i===0)ctx.moveTo(x,y);else ctx.lineTo(x,y);
  }
  ctx.stroke();
 }
 if(live){
  for(let i=0;i<32;i++){const angle=i*Math.PI*2/32,inner=r*.84,outer=inner+r*.15*audioMeter.bands[i];ctx.beginPath();ctx.strokeStyle='rgba('+p.color+',.55)';ctx.lineWidth=1.5;ctx.moveTo(cx+Math.cos(angle)*inner,cy+Math.sin(angle)*inner);ctx.lineTo(cx+Math.cos(angle)*outer,cy+Math.sin(angle)*outer);ctx.stroke();}
 }
 for(let i=0;i<32;i++){
  const a=i*2.399963+t*(.09+(i%4)*.025),distance=r*(.35+(i%11)/16)*(1+level*.12);
  const x=cx+Math.cos(a)*distance,y=cy+Math.sin(a)*distance*.78;
  ctx.beginPath();ctx.fillStyle='rgba('+p.color+','+(.08+.16*(.5+.5*Math.sin(t+i)))+')';ctx.arc(x,y,.55+(i%3)*.28+level*.7,0,Math.PI*2);ctx.fill();
 }
}
