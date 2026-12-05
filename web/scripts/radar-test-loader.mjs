// Cargador para probar módulos TypeScript del radar con node, sin compilar:
// transpila .ts/.tsx, resuelve el alias `@/` y sustituye por dobles de prueba
// lo que toca red o sesión (Supabase, cookies). Los dobles leen
// globalThis.__radarTest, que prepara cada prueba.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath, pathToFileURL} from 'node:url';
import ts from 'typescript';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const live = pathToFileURL(path.join(root, 'lib/radar-live.ts')).href;

const STUBS = {
  'server-only': 'export {};',
  '@/lib/auth/server': 'export async function currentUser() { return globalThis.__radarTest.user; }\nexport async function authServerClient() { return null; }',
  '@/lib/radar-server/admin': `
export const accountsConfigured = () => true;
export class RadarConfigError extends Error {}
export function radarAdmin() { throw new Error('radarAdmin no disponible en pruebas'); }
export async function adminRpc(name, args) { return globalThis.__radarTest.rpc(name, args); }`,
  // Las funciones de datos son dobles; redactOpportunity y el resto, las reales.
  '@/lib/radar-live': `
export * from ${JSON.stringify(live)};
const t = () => globalThis.__radarTest;
export async function radarDetail(id) { return t().records[id] || null; }
export async function radarRecords(ids) { return ids.map(id => t().records[id]).filter(Boolean); }
export async function radarSearch(...args) { t().searchCalls.push(args); return {rows: Object.values(t().records), page: args[2], total: Object.keys(t().records).length}; }
export async function radarLicenses() { return {count: 0, more: false, page: 1, pageSize: 25, rows: [], points: []}; }
export async function radarExport(...args) { t().searchCalls.push(args); return Object.values(t().records); }
export async function radarOptions() { return {provinces: [], municipalities: []}; }`,
};

function fileFor(base) {
  for (const candidate of [base, `${base}.ts`, `${base}.tsx`, path.join(base, 'index.ts')]) {
    if (fs.existsSync(candidate) && fs.statSync(candidate).isFile()) return pathToFileURL(candidate).href;
  }
  return null;
}

export async function resolve(specifier, context, next) {
  if (specifier in STUBS) return {url: `radar-stub:${specifier}`, shortCircuit: true};
  if (specifier.startsWith('@/')) {
    const url = fileFor(path.join(root, specifier.slice(2)));
    if (url) return {url, shortCircuit: true};
  }
  if ((specifier.startsWith('./') || specifier.startsWith('../')) && context.parentURL?.startsWith('file:')) {
    const url = fileFor(path.resolve(path.dirname(fileURLToPath(context.parentURL)), specifier));
    if (url) return {url, shortCircuit: true};
  }
  return next(specifier, context);
}

export async function load(url, context, next) {
  if (url.startsWith('radar-stub:')) return {format: 'module', source: STUBS[url.slice('radar-stub:'.length)], shortCircuit: true};
  if (url.startsWith('file:') && /\.tsx?$/.test(url)) {
    const source = fs.readFileSync(fileURLToPath(url), 'utf8');
    const {outputText} = ts.transpileModule(source, {
      fileName: fileURLToPath(url),
      compilerOptions: {module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2022, jsx: ts.JsxEmit.ReactJSX, verbatimModuleSyntax: false},
    });
    return {format: 'module', source: outputText, shortCircuit: true};
  }
  return next(url, context);
}
