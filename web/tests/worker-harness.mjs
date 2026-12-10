import {parentPort} from 'node:worker_threads';
globalThis.self={postMessage:(data,transfers)=>parentPort.postMessage(data,transfers)};
await import('../lib/csv.worker.js');
parentPort.on('message',data=>self.onmessage({data}));
