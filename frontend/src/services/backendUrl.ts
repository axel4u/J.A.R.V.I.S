// Packaged Tauri Windows WebView uses the fixed local backend, not a remote host.
export const desktop = location.origin === 'http://tauri.localhost' || location.origin === 'https://tauri.localhost' || location.protocol === 'tauri:';
export function backendUrl(path:string){if(!path.startsWith('/')||path.startsWith('//'))throw new Error('Invalid backend path');return desktop?'http://127.0.0.1:8000'+path:path;}
export function eventUrl(){return desktop?'ws://127.0.0.1:8000/ws/events':(location.protocol==='https:'?'wss:':'ws:')+'//'+location.host+'/ws/events';}
