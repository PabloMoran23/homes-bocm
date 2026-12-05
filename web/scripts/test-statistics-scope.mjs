import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { runInNewContext } from "node:vm";
import { spawnSync } from "node:child_process";
import { createStatisticsScope, assertStatisticsScope, nationalStatisticsScope } from "../lib/statistics-scope.mjs";
const fixture = (buildScope = "full") => {
  const s = { buildScope, generatedAt: "2026-10-14T10:00:00Z", total: 3, totalRelevant: 1, byTipo: [{ name: "Plan especial", count: 3 }], byMunicipio: [{ name: "Madrid", count: 2 }], dateRange: { min: "2025", max: "2026" }, byYear: [{ year: "2025", count: 1 }, { year: "2026", count: 2 }], bySource: [{ name: "bocm", count: 2 }, { name: "dogc", count: 1 }], byTerritorio: [{ name: "Madrid", count: 2 }, { name: "Cataluña", count: 1 }] };
  s.statisticsScope = createStatisticsScope(s);
  return s;
};
const summary = fixture();
assert.equal(nationalStatisticsScope(summary).title, "España · cobertura parcial");
assert.equal(nationalStatisticsScope(summary).denominator.count, 3); // all charts use total, never totalRelevant
assert.equal(nationalStatisticsScope(fixture("madrid-public")), null);
for (const change of [
  (s) => delete s.statisticsScope,
  (s) => s.buildScope = "unknown",
  (s) => s.statisticsScope.coverage = "complete",
  (s) => s.statisticsScope.geography = "España completa",
  (s) => s.total++,
  (s) => s.byYear[0].count++,
  (s) => s.byTerritorio[0].count++,
  (s) => s.byTipo[0].count++,
  (s) => s.bySource[0].name = "other",
  (s) => s.dateRange.min = "2000",
  (s) => s.statisticsScope.checkedAt = "invalid",
  (s) => s.statisticsScope.denominator.count = s.totalRelevant,
]) {
  const bad = structuredClone(summary); change(bad);
  assert.throws(() => assertStatisticsScope(bad), /statistics-scope/);
  assert.equal(nationalStatisticsScope(bad), null);
}
for (const bad of [null, {}, { statisticsScope: {} }, { ...summary, byYear: null }]) assert.equal(nationalStatisticsScope(bad), null);
// A new dataset must regenerate its manifest before it can recover.
const updated = structuredClone(summary);
updated.byYear.push({ year: "2027", count: 1 }); updated.dateRange.max = "2027"; updated.total++;
updated.byTerritorio[0].count++; updated.bySource[0].count++;
assert.equal(nationalStatisticsScope(updated), null);
updated.statisticsScope = createStatisticsScope(updated);
assert.equal(nationalStatisticsScope(updated).denominator.count, 4);
assert.deepEqual(createStatisticsScope(updated), updated.statisticsScope);
const python = spawnSync("python3", ["-c", "import json,sys;sys.path.insert(0,'../db');from statistics_scope import create_statistics_scope;print(json.dumps(create_statistics_scope(json.load(sys.stdin))))"], { input: JSON.stringify(summary), encoding: "utf8", cwd: new URL("..", import.meta.url) });
assert.equal(python.status, 0, python.stderr);
assert.deepEqual(JSON.parse(python.stdout), summary.statisticsScope);
// La página del dashboard (/madrid/estadisticas) se retiró: ya no hay adaptador ni vista que probar.
console.log("statistics-scope tests OK: Madrid rejected, drift, failure/recovery, JS/Python parity");
