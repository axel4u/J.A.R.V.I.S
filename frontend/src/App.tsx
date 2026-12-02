import {useState,useCallback} from 'react';
import {Startup} from './components/Startup';
import {CommandCenter} from './components/CommandCenter';
export default function App(){
 const [booting,setBooting]=useState(true);
 const finish=useCallback(()=>setBooting(false),[]);
 return booting?<Startup onComplete={finish}/>:<CommandCenter onReplay={()=>setBooting(true)}/>;
}
