import test from 'node:test';
import assert from 'node:assert/strict';
import {VoiceLifecycle} from '../src/services/voiceLifecycle.ts';
test('capture blocks chat and speech',()=>{const v=new VoiceLifecycle();const t=v.acquire('capture',()=>{});assert.ok(t);assert.equal(v.acquire('chat',()=>{}),null);assert.equal(v.acquire('speech',()=>{}),null);v.release(t);assert.equal(v.operation,null);});
test('capture interrupts speech and stale release is ignored',()=>{const v=new VoiceLifecycle();let stopped=0;const s=v.acquire('speech',()=>stopped++);const c=v.acquire('capture',()=>{});assert.equal(stopped,1);assert.ok(c);v.release(s);assert.equal(v.operation,'capture');v.release(c);assert.equal(v.operation,null);});
test('chat interrupts speech and blocks capture',()=>{const v=new VoiceLifecycle();let stopped=false;v.acquire('speech',()=>{stopped=true;});const c=v.acquire('chat',()=>{});assert.ok(c);assert.ok(stopped);assert.equal(v.acquire('capture',()=>{}),null);});
test('duplicate speech is rejected',()=>{const v=new VoiceLifecycle();v.acquire('speech',()=>{});assert.equal(v.acquire('speech',()=>{}),null);});
