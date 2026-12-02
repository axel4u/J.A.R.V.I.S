import {useState,useCallback} from 'react';
import {NeuralOrb, type OrbState} from './components/NeuralOrb';
import {Startup} from './components/Startup';
const states:OrbState[]=['idle','listening','thinking','speaking','approval','error'];
export default function App(){
 const [booting,setBooting]=useState(true);
 const finish=useCallback(()=>setBooting(false),[]);
 const [state,setState]=useState<OrbState>('idle');
 if(booting)return <Startup onComplete={finish}/>;
 return <main className="shell"><header><div className="wordmark">J.A.R.V.I.S<span>NEURAL INTERFACE / 01</span></div><button className="preview replay" onClick={()=>setBooting(true)}>Replay intro</button></header><section className="stage" aria-label="Neural core"><div className="eyebrow">PERSONAL INTELLIGENCE SYSTEM</div><NeuralOrb state={state}/><h1>Intelligence, in motion.</h1><p>Just A Rather Very Intelligent System.</p><div className="controls" aria-label="Simulated operating states">{states.map(s=><button key={s} aria-pressed={s===state} onClick={()=>setState(s)}>{s}</button>)}</div></section><footer><span>LOCAL INTERFACE / PROTOTYPE</span><span>Simulated states · No microphone or backend connected</span></footer></main>;
}
