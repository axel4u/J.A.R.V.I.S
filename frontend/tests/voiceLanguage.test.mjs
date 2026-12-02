import test from 'node:test';
import assert from 'node:assert/strict';
import {speechParts,localVoice} from '../src/services/voiceLanguage.ts';
test('mixed script order',()=>assert.deepEqual(speechParts('Hello বাংলা हिंदी','auto').map(p=>p.language),['en','bn','hi']));
test('manual pronunciation',()=>assert.equal(speechParts('namaste','hi')[0].language,'hi'));
test('remote voice rejected',()=>assert.equal(localVoice([{localService:false,lang:'bn-IN'}],'bn'),undefined));
test('local voice matched',()=>{const voice={localService:true,lang:'hi-IN'};assert.equal(localVoice([voice],'hi'),voice);});
test('blank text',()=>assert.deepEqual(speechParts('   ','auto'),[]));
