export const audioMeter={active:false,level:0,bands:new Float32Array(32),quiet:false};
export function resetMeter(){audioMeter.active=false;audioMeter.level=0;audioMeter.bands.fill(0);audioMeter.quiet=false;}
export function createMeter(analyser:AnalyserNode){
 analyser.fftSize=1024;analyser.smoothingTimeConstant=.75;
 const time=new Float32Array(analyser.fftSize),freq=new Uint8Array(analyser.frequencyBinCount);
 let quietSince:number|null=null;
 return (now:number)=>{
  analyser.getFloatTimeDomainData(time);analyser.getByteFrequencyData(freq);
  let sum=0;for(const x of time)sum+=x*x;
  const rms=Math.sqrt(sum/time.length);
  audioMeter.active=true;audioMeter.level=.65*audioMeter.level+.35*Math.min(1,rms*5);
  for(let i=0;i<32;i++){const a=Math.floor(i*freq.length/32),b=Math.floor((i+1)*freq.length/32);let total=0;for(let j=a;j<b;j++)total+=freq[j];audioMeter.bands[i]=total/(255*(b-a));}
  if(rms<.012){quietSince??=now;}else quietSince=null;
  audioMeter.quiet=quietSince!==null&&now-quietSince>=1500;
 };
}
