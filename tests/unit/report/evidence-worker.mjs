// Run the shipped browser worker with its real WASM engine and local file transport.
import {readFile} from "node:fs/promises";
import {resolve} from "node:path";
import {pathToFileURL} from "node:url";

const [folder, cases] = process.argv.slice(2);
const location = pathToFileURL(resolve(folder, "worker.js"));
let deliver;
globalThis.self = {location, performance, postMessage(message) {
  if (message.type !== "progress") deliver(message);
}};
globalThis.fetch = async url => {
  const path = new URL(url);
  return new Response(await readFile(path), {headers: {
    "Content-Type":path.pathname.endsWith(".wasm") ? "application/wasm" : "application/json"
  }});
};
await import(location.href);
async function send(message) {
  const next = new Promise(resolve => { deliver = resolve; });
  await self.onmessage({data:message});
  const result = await next;
  if (result.error || result.envelope?.error) throw Error(result.error || result.envelope.error);
  return result;
}
const loaded = await send({type:"load"});
if (loaded.skipped) throw Error("Worker skipped graph relationships");
const results = [];
for (const params of JSON.parse(cases)) {
  const query = loaded.queries.find(q => q.name === ("source" in params ? "without_intermediary" : "evidence_paths"));
  const {envelope} = await send({type:"run",id:1,statement:query.text,params});
  results.push(envelope.rows.map(r => [r.id,r.hops]));
}
console.log(JSON.stringify(results));

