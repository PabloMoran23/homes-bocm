# Merge PRs municipio (babysitter)

Eres un agente de Cursor en el repo `homes-bocm` (`poc-bocm/`). Tu trabajo es **revisar PRs abiertas de onboarding de municipios**, validarlas, **mergear las que pasen** y **cerrar el ciclo en `main`** para que el panel admin (`/admin/municipios`) refleje el estado.

**No implementes municipios nuevos.** Solo revisión + merge.

---

## Paso 0 — Contexto

```bash
cd poc-bocm   # raíz del repo clonado
git fetch origin
git checkout main
git pull origin main
pip install -r requirements-municipio.txt
```

Variables útiles en el entorno del agente:

```
GITHUB_TOKEN=...   # gh auth en cloud agents suele venir preconfigurado
```

**No necesitas `SUPABASE_DB_URL` en Cursor.** Tras merge a `main`, el cron **Refresh municipios** (GitHub Actions) hace la ingesta con el secret del repo.

---

## Paso 1 — Inventario de PRs

```bash
PYTHONPATH=. python3 -m municipio merge-review
```

Interpreta el JSON:

- `candidates[]` — PRs abiertas de portales municipales
- `slug` — municipio detectado (rama `automation/municipio-<slug>` o manifest en el diff)
- `checksSummary.allGreen` — CI de GitHub verde
- `mergeable` — debe ser `MERGEABLE`

Si no hay candidatas, termina: **"Sin PRs municipio pendientes de merge."**

---

## Paso 2 — Procesar **una PR por ejecución** (evita conflictos en `queue.yaml`)

Orden de prioridad:

1. PR con checks verdes y `mergeable=MERGEABLE`
2. Si varias, la de **número más bajo** (más antigua)

Para la PR elegida (`NUMBER`, `SLUG`, `URL`):

### 2a. Checkout de la rama

```bash
gh pr checkout NUMBER
```

### 2b. Check estático (rápido)

```bash
chmod +x scripts/check-municipio-pr-static.sh scripts/validate-municipio-onboard.sh
./scripts/check-municipio-pr-static.sh SLUG
```

Falla si falta manifest, RESEARCH, adapter o import roto.

### 2c. Validación completa (scrape + parity)

```bash
./scripts/validate-municipio-onboard.sh SLUG
```

Criterios mínimos para merge:

- `parity overall` ≠ `none`
- `proyectos` ≥ 1 fila
- `with_coords` ≥ 1

Si `overall=partial` pero hay datos reales (proyectos + coords), **puedes mergear** y documentar limitaciones en comentario de PR.

Si falla por portal caído / timeout: **no mergear**. Comenta en la PR y opcionalmente:

```bash
git checkout main
PYTHONPATH=. python3 -m municipio queue fail --municipio SLUG --error "validación fallida: <motivo>"
```

(abre issue en comentario, no cierres la PR sin explicación)

### 2d. Revisar diff (scope)

La PR solo debe tocar:

- `data/municipios/SLUG/**`
- `municipio/adapters/*.py` (el del municipio)
- **No debe** incluir `queue.yaml` marcado como `done` (se marca al publicar)
- **No debe** tocar `web/`, `output/`, `.github/` salvo bugfix acordado

Si hay cambios fuera de scope → comentar y **no mergear**.

### 2e. CI GitHub

```bash
gh pr checks NUMBER
gh pr view NUMBER --json mergeable,reviewDecision,statusCheckRollup
```

Espera/reintenta si checks `pending`. No hay workflow de validación del municipio en Actions; el gate es el script local del paso anterior.

---

## Paso 3 — Merge

```bash
gh pr merge NUMBER --squash --delete-branch --subject "feat(municipio): portal ayuntamiento <Nombre>"
```

Si `--merge` falla por conflictos:

```bash
git checkout main && git pull
gh pr checkout NUMBER
git merge origin/main
# resolver solo conflictos triviales en adapter/manifest; si queue.yaml conflicta, quédate con main y no incluyas queue en la PR
git push
```

Re-ejecuta checks y reintenta merge.

---

## Paso 4 — Tras el merge

No hay workflow de post-merge. El cron **Refresh municipios** de GitHub Actions hace la
primera ingesta del municipio en su siguiente pasada. No ejecutes `post-merge-municipio.sh`
en el agente: la publicación inmediata, si se pide, se hace en local.

---

## Reglas

- **Máximo 1 merge por ejecución** (esta automation corre cada pocos días; el backlog se vacía en varias runs).
- **No fuerces merge** si parity `none` o 0 proyectos.
- **No toques** pipeline Madrid capital (`sector_geometry/madrid_*`).
- Prefiere `--squash` para historial limpio.
- Si la PR es claramente basura (adapter vacío, portal inventado): cierra con comentario y `queue fail`, no merge.

---

## Criterios de éxito de la run

- [ ] Inventario PRs ejecutado (`merge-review`)
- [ ] 0 o 1 PR mergeada con validación documentada
- [ ] Resumen final: PR URL, slug, parity

---

## Comandos de referencia

```bash
PYTHONPATH=. python3 -m municipio merge-review
PYTHONPATH=. python3 -m municipio export-admin   # payload panel admin
gh pr list --state open --label "" 
gh pr checks NUMBER
```
