"use strict";
(async function () {
  const el = id => document.getElementById(id);
  const status = message => { el("status").textContent = message; };
  if (location.protocol === "file:") {
    status("Serve this report with tracehound serve to query its graph.");
    return;
  }
  const element = (tag, text) => Object.assign(document.createElement(tag), {textContent: text});
  const docs = new Map(), sources = new Map(), outgoing = new Map(), publishers = new Map(), claims = new Map();
  function append(map, key, value) {
    if (!map.has(key)) map.set(key, []);
    map.get(key).push(value);
  }
  const title = key => docs.get(key)?.headline || sources.get(key)?.name || key;
  let sentences = {};
  let omitted = null, revision = 0, query, relayQuery, worker, serial = 0;
  const pending = new Map();
  let baseline = [], active = [];
  const initial = new URLSearchParams(location.search);
  let run, requestedPath = initial.get("path"), restoreWarning = "";
  function updateLink() {
    const url = new URL(location.pathname, location.href);
    const params = url.searchParams;
    params.set("run", run);
    params.set("id", el("document").value);
    params.set("mode", el("mode").value);
    if (el("path").value) params.set("path", el("path").value);
    if (el("document").value === initial.get("id") && initial.has("to")) params.set("to", initial.get("to"));
    if (omitted) {
      params.set("from", omitted.from_key);
      params.set("omit", omitted.to_key);
      params.set("kind", omitted.properties.kind);
    }
    el("permalink").href = url.href;
    el("sharing").hidden = false;
  }
  el("copy").onclick = async () => {
    try {
      await navigator.clipboard.writeText(el("permalink").href);
      status("Evidence link copied.");
    } catch {
      status("Copy the link address from Open this comparison.");
    }
  };
  function paths(id, mode, edge) {
    return new Promise((resolve, reject) => {
      const key = ++serial;
      pending.set(key, {resolve, reject});
      const relay = mode.startsWith("relay:");
      worker.postMessage({type:"run", id:key, statement:relay ? relayQuery : query, params:relay ? {
        id, source:mode.slice(6)
      } : {
        id, mode, omit_from:edge?.from_key || "", omit_to:edge?.to_key || "", omit_kind:edge?.properties.kind || ""
      }});
    });
  }
  function explain(edge, allowExclusion) {
    const p = edge.properties, container = document.createElement("details");
    const basis = p.resolution === "claim_date" ? "Inferred article from outlet, claim and date" :
      p.kind === "reference" || p.resolution === "external_id" ? "Imported citation record" : p.kind === "link" ? "Explicit link" : "Outlet credit";
    container.append(element("summary", title(edge.from_key) + " → " + title(edge.to_key) + " · " + basis));
    if (p.evidence) container.append(element("p", "Recorded evidence: " + p.evidence));
    const indexes = p.sentence_indexes || [];
    const mentions = (claims.get(edge.from_key) || []).filter(c =>
      c.properties.sentence_indexes?.some(i => indexes.includes(i)));
    const quotes = new Set(indexes.map(i => sentences[edge.from_key]?.[i]).filter(Boolean));
    if (indexes.includes(0) && docs.get(edge.from_key)?.headline) quotes.add(title(edge.from_key));
    for (const mention of mentions) {
      const positions = mention.properties.sentence_indexes || [];
      const snippets = mention.properties.quotes || [];
      if (snippets.length === 1 && indexes.includes(positions[0])) quotes.add(snippets[0]);
      if (snippets.length === positions.length) {
        positions.forEach((i,j) => { if (indexes.includes(i) && snippets[j]) quotes.add(snippets[j]); });
      }
    }
    for (const quote of quotes) container.append(element("blockquote",quote));
    if (p.purpose?.length) container.append(element("p","Citation purpose: " + p.purpose.join(", ")));
    const outlet = p.credited_source || (edge.to_label === "Source" && p.kind.includes("credit") ? edge.to_key : null);
    if (outlet) {
      const citing = docs.get(edge.from_key);
      const choices = (publishers.get(outlet) || []).filter(key => {
        const doc = docs.get(key);
        return doc && doc.counted && citing.date && doc.date && key !== edge.from_key &&
          (doc.published_at || doc.date+"T00:00:00Z") <= (citing.published_at || citing.date+"T23:59:59Z") &&
          (claims.get(key) || []).some(c => mentions.some(m => m.to_key === c.to_key));
      });
      container.append(element("p","Credited source: " + title(outlet)));
      if (choices.length) {
        container.append(element("p","Articles matching the recorded source, claim and date:"));
        const list = document.createElement("ul");
        for (const key of choices) list.append(element("li",title(key)));
        container.append(list);
      }
    }
    if (allowExclusion && edge.to_label === "Document") {
      const button = element("button","Set aside this citation");
      button.onclick = () => {
        if (el("mode").value.startsWith("relay:")) el("mode").value = "all";
        if (edge.from_key === el("document").value) el("document").value = edge.to_key;
        omitted = edge;
        refresh();
      };
      container.append(button);
    }
    return container;
  }
  function renderPath() {
    const id = el("path").value;
    const kept = active.find(r => r.id === id);
    const original = baseline.find(r => r.id === id);
    const row = kept || original;
    const target = el("steps");
    target.replaceChildren();
    if (!row) return;
    if (kept && original && kept.hops > original.hops) {
      target.append(element("p", "The shortest route grew from "+original.hops+" to "+kept.hops+" citations."));
      const previous = element("details","");
      previous.append(element("summary","Inspect the previous shortest route"));
      for (let i = original.nodes.length - 1; i > 0; i--) {
        const edge = (outgoing.get(original.nodes[i]) || []).find(e =>
          e.to_key === original.nodes[i-1] && e.properties.kind === original.kinds[i-1]);
        if (edge) previous.append(explain(edge,false));
      }
      target.append(previous);
    }
    target.append(element("p",kept ? "A surviving citation path" : "Previous path · no qualifying route remains"));
    for (let i = row.nodes.length - 1; i > 0; i--) {
      const edge = (outgoing.get(row.nodes[i]) || []).find(e =>
        e.to_key === row.nodes[i-1] && e.properties.kind === row.kinds[i-1]);
      if (edge) {
        const panel = explain(edge,true);
        const mode = el("mode").value;
        const reason = edge === omitted ? "This citation was set aside." :
          mode === "documented" && edge.properties.resolution === "claim_date" ? "This article attribution is inferred." :
          mode === "reliance" && !(edge.properties.purpose || []).some(v => ["methodology","result"].includes(v)) ?
            "This reference has no recorded method or result purpose." :
          mode === "direct" && row.hops > 1 ? "This route requires multiple hops." :
          mode.startsWith("relay:") && i > 1 && publishers.get(mode.slice(6))?.includes(edge.to_key) ?
            "This route used the selected source as an intermediary." : "";
        if (!kept && reason) { panel.open = true; panel.append(element("p", reason)); }
        target.append(panel);
      }
    }
  }
  async function refresh() {
    const generation = ++revision, id = el("document").value, mode = el("mode").value;
    el("sharing").hidden = true;
    el("steps").replaceChildren(); el("path").replaceChildren(); el("summary").textContent = "";
    el("reset").hidden = !omitted;
    const requested = new URLSearchParams(location.search);
    el("outgoing").replaceChildren(...(outgoing.get(id) || []).map(edge => {
      const panel = explain(edge,true);
      if (requested.get("id") === id && requested.get("to") === edge.to_key) panel.open = true;
      return panel;
    }));
    status("Tracing citations in Relate…");
    try {
      const all = await paths(id,"all",null);
      if (generation !== revision) return;
      const kept = mode === "all" && !omitted ? all : await paths(id,mode,omitted);
      if (generation !== revision) return;
      baseline = all; active = kept;
      const ids = new Set(kept.map(r => r.id));
      const distances = new Map(all.map(r => [r.id,r.hops]));
      const excluded = all.filter(r => !ids.has(r.id));
      const longer = kept.filter(r => r.hops > distances.get(r.id));
      const unchanged = kept.filter(r => r.hops === distances.get(r.id));
      for (const [label, rows] of [["Excluded",excluded],["Longer route",longer],["Retained",unchanged]]) {
        for (const row of rows) el("path").add(new Option(label+" · "+title(row.id),row.id));
      }
      if (requestedPath) {
        if (all.some(row => row.id === requestedPath)) el("path").value = requestedPath;
        else restoreWarning = "The linked citing document is outside this comparison.";
        requestedPath = null;
      }
      el("summary").textContent = kept.length+" of "+all.length+" citing documents remain within six hops. Direct: "+
        kept.filter(r => r.hops === 1).length+" of "+all.filter(r => r.hops === 1).length+".";
      if (!all.length) {
        el("summary").textContent = "This investigation contains no counted document with a recorded citation path "+
          "to the selected record within six hops. Other sources may cite it outside this collection.";
      }
      if (mode.startsWith("relay:")) {
        el("summary").textContent += " Without "+title(mode.slice(6))+" as an intermediary, "+
          excluded.length+" lose every recorded route within six hops and "+longer.length+" need a longer route.";
      }
      status(omitted ? "Set aside: "+title(omitted.from_key)+" → "+title(omitted.to_key) : "Graph ready.");
      renderPath();
      if (restoreWarning) { status(restoreWarning); restoreWarning = ""; }
      updateLink();
    } catch (error) { if (generation === revision) status(String(error)); }
  }
  try {
    const response = await fetch("graph.json");
    if (!response.ok) throw Error("Cannot read graph.json");
    const graph = await response.json();
    run = graph.run;
    if (initial.has("run") && initial.get("run") !== run) throw Error("This link belongs to another investigation or generation.");
    const excerpts = await fetch("evidence-sentences.json");
    if (excerpts.ok) sentences = await excerpts.json();
    let domain;
    for (const n of graph.nodes) {
      const p = n.properties;
      if (n.label === "Document") docs.set(p.id,p);
      if (n.label === "Source") sources.set(p.key,p);
      if (n.label === "Run") domain = p.domain || p.adapter;
    }
    for (const e of graph.relationships) {
      if (e.type === "CITES") append(outgoing,e.from_key,e);
      if (e.type === "PUBLISHED") append(publishers,e.from_key,e.to_key);
      if (e.type === "CARRIES") append(claims,e.from_key,e);
    }
    for (const [key,p] of [...docs].sort((a,b) => title(a[0]).localeCompare(title(b[0])))) {
      el("document").add(new Option(title(key),key));
    }
    const requested = new URLSearchParams(location.search).get("id");
    if (requested && !docs.has(requested)) throw Error("The linked document is missing from this investigation.");
    const incoming = new Map();
    for (const edges of outgoing.values()) {
      for (const key of new Set(edges.filter(e => e.to_label === "Document").map(e => e.to_key))) {
        if (docs.get(key)?.counted) incoming.set(key,(incoming.get(key) || 0) + 1);
      }
    }
    const mostCited = [...incoming.keys()].sort((a,b) => incoming.get(b)-incoming.get(a))[0];
    if (docs.has(requested) || mostCited) el("document").value = docs.has(requested) ? requested : mostCited;
    for (const [key,label] of [["all","All recorded citations"],["direct","Direct citations only"],
      ["documented","Documented links and references"],["reliance","Method or result references"]]) {
      if (key !== "reliance" || domain === "papers") el("mode").add(new Option(label,key));
    }
    el("path").onchange = () => { renderPath(); updateLink(); };
    const relayGroup = document.createElement("optgroup");
    relayGroup.label = "Trace without an intermediary";
    for (const key of [...publishers.keys()].sort((a,b) => title(a).localeCompare(title(b)))) {
      relayGroup.append(new Option("Without "+title(key)+" as intermediary","relay:"+key));
    }
    el("mode").append(relayGroup);
    if (initial.has("mode")) {
      el("mode").value = initial.get("mode");
      if (!el("mode").value) throw Error("The linked comparison mode is unavailable.");
    }
    if (initial.has("omit")) {
      omitted = (outgoing.get(initial.get("from")) || []).find(e => e.to_label === "Document" &&
        e.to_key === initial.get("omit") && e.properties.kind === initial.get("kind"));
      if (!omitted || el("mode").value.startsWith("relay:")) throw Error("The linked citation exclusion is unavailable.");
    }
    el("mode").onchange = () => {
      if (el("mode").value.startsWith("relay:")) omitted = null;
      refresh();
    };
    el("document").onchange = () => { omitted = null; refresh(); };
    el("reset").onclick = () => { omitted = null; refresh(); };
    worker = new Worker("worker.js",{type:"module"});
    worker.onerror = event => status("Relate worker failed: "+event.message);
    worker.onmessage = ({data}) => {
      if (data.type === "loaded") {
        query = data.queries.find(q => q.name === "evidence_paths").text;
        relayQuery = data.queries.find(q => q.name === "without_intermediary").text;
        el("controls").hidden = false; refresh();
      } else if (data.type === "result") {
        const request = pending.get(data.id);
        if (request) {
          pending.delete(data.id);
          if (data.envelope.error) request.reject(Error(data.envelope.error));
          else request.resolve(data.envelope.rows);
        }
      } else if (data.type === "progress") status(data.text);
      else if (data.error) status(data.error);
    };
    worker.postMessage({type:"load"});
  } catch (error) { status(String(error)); }
})();
