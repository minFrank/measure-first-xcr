// api.js — fetch wrapper (contract: plans/api-contract.yaml)
const BASE = import.meta.env.DEV ? "" : "";

export async function get(path) {
  const r = await fetch(BASE + path);
  if (!r.ok) {
    let detail = "";
    try { detail = (await r.json()).detail || ""; } catch { /* ignore */ }
    throw new Error(`${r.status} ${path} ${detail}`);
  }
  return r.json();
}

export function envelopeItems(d) {
  if (d && Array.isArray(d.items)) return d.items;
  return d;
}

export async function post(path, payload) {
  const r = await fetch(BASE + path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload || {}),
  });
  if (!r.ok) {
    let detail = "";
    try { detail = (await r.json()).detail || ""; } catch { /* ignore */ }
    throw new Error(`${r.status} ${path} ${detail}`);
  }
  return r.json();
}
