import assert from "node:assert/strict";
import fs from "node:fs";
import vm from "node:vm";
import { webcrypto } from "node:crypto";
import ts from "typescript";

function load(file, globals = {}) {
  const source = ts.transpileModule(fs.readFileSync(new URL(file, import.meta.url), "utf8"), { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 } }).outputText;
  const exports = {};
  vm.runInNewContext(source, { exports, ...globals }, { filename: file });
  return exports;
}
const { sanitizeAnalyticsBatch } = load("../lib/analytics-validation.ts");
const now = Date.now();
const event = { id: webcrypto.randomUUID(), session: webcrypto.randomUUID(), page: webcrypto.randomUUID(), name: "boletin_buscar", path: "/boletin", source: "google", at: now, props: { q: "private address", lat: 40.45, distrito: "Hortaleza", resultados: 0, active_seconds: -5 } };
const clean = sanitizeAnalyticsBatch({ events: [event] }, now);
assert.equal(clean[0].props.distrito, "Hortaleza");
assert.equal(clean[0].props.resultados, 0);
assert.equal(clean[0].props.active_seconds, 0);
assert.equal("q" in clean[0].props, false);
assert.equal("lat" in clean[0].props, false);
for (const changed of [{ path: "/boletin?q=secret" }, { path: "/ubicacion/123" }, { at: now - 90000000 }, { name: "arbitrary" }, { session: "invalid" }]) {
  assert.equal(sanitizeAnalyticsBatch({ events: [{ ...event, ...changed }] }, now), null);
}
assert.equal(sanitizeAnalyticsBatch({ events: [] }), null);
assert.equal(sanitizeAnalyticsBatch({ events: Array(21).fill(event) }), null);

function storage() {
  const map = new Map();
  return { getItem: k => map.get(k) || null, setItem: (k,v) => map.set(k,v), removeItem: k => map.delete(k), map };
}
let clock = now;
const batches = [];
const localStorage = storage();
const sessionStorage = storage();
const location = { pathname: "/proyecto/demo", hostname: "homes-urbanismo.es" };
const navigator = { webdriver: false, sendBeacon: () => false };
const a = load("../lib/session-analytics.ts", { process: { env: { NEXT_PUBLIC_SESSION_ANALYTICS: "1" } }, window: new EventTarget(), Event, URL, document: { referrer: "https://www.google.com/search?q=private" }, location, navigator, localStorage, sessionStorage, crypto: webcrypto, Date: class extends Date { static now() { return clock; } }, fetch: async (_url,opts) => { batches.push(JSON.parse(opts.body)); return { status: 204 }; } });
// Llegada desde un correo de avisos (?via=aviso): origen «correo» aunque haya página de origen.
{
  const sent = [];
  const mail = load("../lib/session-analytics.ts", { process: { env: { NEXT_PUBLIC_SESSION_ANALYTICS: "1" } }, window: new EventTarget(), Event, URL, document: { referrer: "https://mail.google.com/" }, location: { pathname: "/radar", search: "?o=x&via=aviso&a=1&t=abc", hostname: "homes-urbanismo.es" }, navigator: { webdriver: false, sendBeacon: () => false }, localStorage: storage(), sessionStorage: storage(), crypto: webcrypto, Date, fetch: async (_url, opts) => { sent.push(JSON.parse(opts.body)); return { status: 204 }; } });
  mail.startAnalyticsPage(); await mail.flushAnalytics();
  assert.ok(sent[0].events.every(e => e.source === "correo"), "Las visitas desde el correo cuentan como «correo»");
  assert.ok(sent[0].events.every(e => e.path === "/radar"), "Sin parámetros en la ruta");
}
localStorage.setItem("homes_analytics_consent_v1", JSON.stringify({ value: "rejected", at: now }));
assert.equal(a.measurementAllowed(), true, "Measurement starts by default even with a legacy preference");
// Child effects can send a fiche event before the global page effect.
a.recordSessionEvent("ficha_proyecto_ver", { id: "demo" });
const firstPage = a.startAnalyticsPage();
await a.flushAnalytics();
assert.equal(batches[0].events.filter(e => e.name === "page_view").length, 1, "No double counting on initial effects");
assert.ok(batches[0].events.every(e => e.source === "google"));
assert.ok(batches[0].events.every(e => !JSON.stringify(e).includes("private")));
const firstSession = batches[0].events[0].session;
location.pathname = "/explore";
a.recordPageEngagement(firstPage, { active_seconds: 20, scroll_percent: 50 });
a.startAnalyticsPage(); a.recordSessionEvent("mapa_buscar", { resultados: 0 }); await a.flushAnalytics();
assert.ok(batches[1].events.every(e => e.session === firstSession), "Navigation stays in same session");
assert.equal(batches[1].events[0].path, "/proyecto/demo", "Previous page engagement belongs to previous route");
clock += 31 * 60 * 1000;
a.recordSessionEvent("mapa_seleccionar", { kind: "proyecto" });
a.recordPageEngagement(firstPage, { active_seconds: 1500 });
await a.flushAnalytics();
assert.notEqual(batches[2].events[0].session, firstSession, "Idle session rotates");
assert.equal(batches[2].events.some(e => e.name === "page_engagement"), false, "Old engagement cannot leak to new session");
navigator.webdriver = true; location.pathname = "/boletin"; a.startAnalyticsPage(); await a.flushAnalytics();
assert.equal(batches.length, 4, "Declared automation is included");
assert.equal(batches[3].automated, true, "Automation is marked for later filtering");
navigator.webdriver = false; location.pathname = "/admin/analitica";
a.startAnalyticsPage(); await a.flushAnalytics();
assert.equal(batches.length, 5, "Admin pages are included");
assert.ok(sanitizeAnalyticsBatch({ events: batches[4].events }, clock), "Admin events are accepted");
assert.equal("consent" in batches[0], false, "Default measurement does not claim explicit consent");
assert.equal(a.safeAnalyticsPath("/ubicacion/secret?address=private"), "/ubicacion");
console.log("Session analytics: default measurement, privacy, deduplication, navigation, expiry and traffic inclusion checks passed.");
