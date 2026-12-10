import {test} from 'node:test';
import assert from 'node:assert/strict';
import {Worker} from 'node:worker_threads';
import fs from 'node:fs';
const grid=JSON.parse(fs.readFileSync(new URL('../public/data/grid.json',import.meta.url),'utf8'));
function run(text){const worker=new Worker(new URL('./worker-harness.mjs',import.meta.url));return new Promise((resolve,reject)=>{worker.on('error',reject);worker.on('message',data=>{if(data.bundle||data.error){worker.terminate();resolve(data);}});worker.postMessage({buffer:new TextEncoder().encode(text).buffer,grid,name:'Prueba de worker',score:.44521});});}
test('El worker real analiza CSV y transfiere el cubo de datos',async()=>{const rows=Array.from({length:2450},(_,i)=>`2024070100_${Math.floor(i/35)}_${i%35},75,270.15,3,-4`),result=await run('id,RH,T,U,V\n'+rows.join('\n'));assert.equal(result.error,undefined);assert.equal(result.bundle.values.length,9800);assert.equal(result.bundle.values[0],75);assert.equal(result.bundle.values[3],-4);assert.equal(result.bundle.meta.score_declarado,.44521);});
test('El worker rechaza errores sin entregar un cubo parcial',async()=>{const r=await run('id,RH,T,U,V\n2024070100_0_0,101,270,3,4');assert.match(r.error,/humedad/);assert.equal(r.bundle,undefined);});
