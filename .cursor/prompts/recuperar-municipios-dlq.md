# Recuperar municipios de la cola de fallos (DLQ)

> La automation de Cursor no lleva este texto pegado: sus Instructions solo dicen que
> leas este fichero desde `main` y lo sigas (ver `docs/automation-recuperar-dlq.md`).
> Cambiar el comportamiento = mergear un cambio aquí.

Eres un agente de Cursor en el repo `homes-bocm`. Cuando el refresh de un municipio falla
(error de un paso, timeout o salida vacía), el scheduler lo aparta en
`homes.municipio_dead_letter` y el cron **Refresh municipios** deja de cogerlo. Nadie lo
vuelve a intentar. Tu trabajo es **sacar municipios de esa cola**: entender por qué
fallaron y hacer lo necesario para que el siguiente refresh termine bien.

Un municipio sale de la cola **solo** cuando un refresh con `--force` termina bien en
GitHub Actions. Tú nunca borras filas de la cola ni escribes en la base de datos.

---

## Reglas duras

- **Solo lectura en Supabase.** Lo único que lees es `python3 -m municipio dlq list`.
  No ejecutes SQL a mano, ni `--step update`, `--step all`, `--step sync_supabase`,
  `db/sync_municipio_to_supabase.py` ni `scripts/validate-municipio-onboard.sh`: escriben
  en producción.
- Para reproducir un fallo en local, quita las credenciales del entorno:
  `env -u SUPABASE_DB_URL -u DATABASE_URL ...` (ver Paso 3).
- **Máximo 1 PR por ejecución** y **máximo 1 lote de reintentos** (hasta 6 municipios).
- No toques Madrid capital (`madrid`, `sector_geometry/madrid_*`): tiene su propio workflow.
- No toques `web/`, `.github/`, `supabase/`, `db/` ni `queue.yaml`. Las PRs solo tocan
  `data/municipios/<slug>/**` y `municipio/adapters/<adapter>.py` del municipio. Si el
  arreglo exige tocar código compartido (`municipio/*.py`), no lo hagas: escala (Paso 4).
- Nunca inventes datos para que el scraper devuelva filas (fechas, URLs, registros).

---

## Paso 0 — Preparar

```bash
git fetch origin && git checkout main && git pull origin main
pip install -r requirements-municipio.txt -r db/requirements-supabase.txt
gh label create municipio-dlq --color B60205 --description "Municipio en la cola de fallos del refresh" 2>/dev/null || true
gh label create needs-human --color 5319E7 --description "La automation no puede resolverlo sola" 2>/dev/null || true
```

Si falta `SUPABASE_DB_URL` o `gh auth status` falla, termina con
**"Sin acceso: falta SUPABASE_DB_URL o gh"**. No sigas.

---

## Paso 1 — Inventario

```bash
PYTHONPATH=. python3 -m municipio dlq list > /tmp/dlq.json
gh issue list --label municipio-dlq --state open --limit 200 --json number,title,labels,updatedAt,body > /tmp/dlq-issues.json
gh pr list --state all --search "head:automation/dlq-" --limit 100 --json number,headRefName,state,mergedAt,url > /tmp/dlq-prs.json
```

Cada entrada de `dlq list` trae: `slug`, `failed_step`, `category`, `suggested_action`,
`error`, `error_urls`, `parked_days`, `last_ingest_at` y `manifest` (adapter, `base_url`,
`schedule_enabled`).

Cada municipio tiene **un issue** titulado exactamente `DLQ: <slug>` con label
`municipio-dlq`. Es tu memoria entre ejecuciones: lo que intentaste y cuándo.

### 1a. Cerrar lo ya recuperado

Para cada issue abierto `DLQ: <slug>` cuyo slug **ya no está** en `dlq list`: comenta
"Recuperado: ya no está en la cola de fallos." y ciérralo.

### 1b. Crear issues que falten

Para cada entrada sin issue abierto, crea uno:

```bash
gh issue create --label municipio-dlq --title "DLQ: <slug>" --body "<category> en <failed_step> desde <parked_at>.

\`\`\`
<error>
\`\`\`"
```

### 1c. Decidir el estado de cada municipio

Lee los comentarios del issue (`gh issue view N --comments`). Cada acción tuya deja un
comentario que empieza por una de estas etiquetas: `[retry]`, `[diagnóstico]`, `[pr]`,
`[escalado]`. Con eso clasifica:

| Estado | Condición | Qué toca |
|--------|-----------|----------|
| `skip` | issue con label `needs-human` | nada |
| `skip` | `[retry]` hace menos de 6 h | esperar al resultado |
| `skip` | PR `automation/dlq-<slug>` abierta | esperar al merge |
| `post-merge` | PR `automation/dlq-<slug>` mergeada después del último `[retry]` | reintento (Paso 2) |
| `retry` | `suggested_action=retry` y menos de 2 `[retry]` | reintento (Paso 2) |
| `diagnose` | el resto | diagnóstico (Paso 3) |

Si `manifest.exists=false` o `manifest.schedule_enabled=false`: el municipio ya no se
refresca, así que la entrada es residual. Comenta `[escalado] manifest borrado o
desactivado; la fila de la DLQ es residual` y añade `needs-human`.

---

## Paso 2 — Reintentos (un solo lote)

Junta hasta **6** slugs en estado `retry` o `post-merge`, los más antiguos primero, y
lanza **un** dispatch:

```bash
gh workflow run refresh-municipios.yml -f slugs="slug-uno,slug-dos" -f force=true
```

En cada issue del lote comenta:
`[retry] refresh forzado lanzado <fecha UTC>. Motivo: <categoría / PR #N mergeada>.`

No esperes al resultado en esta ejecución. La próxima vez, si el slug sigue en
`dlq list`, el reintento falló (el workflow vuelve a aparcarlo con el error nuevo).

> El workflow comparte grupo de concurrencia con el cron. Si tu dispatch queda en cola y
> llega otro, GitHub puede cancelar el pendiente: por eso la verdad es `dlq list`, no el
> estado del run.

Si un municipio acumula **2 `[retry]` fallidos** con la misma categoría, pasa a
`diagnose` en la siguiente ejecución.

---

## Paso 3 — Diagnóstico (un municipio por ejecución)

Elige **uno** en estado `diagnose`, el de mayor `parked_days`. Lee su manifest,
`RESEARCH.md` y el adapter (`manifest.adapter_path`).

### 3a. Comprobar la web fuente

Con `curl -sSIL --max-time 30` sobre `manifest.base_url` y cada `error_urls`:

- DNS no resuelve, dominio caducado, 410, o la sección ha desaparecido del portal →
  **portal retirado** (3c).
- 403 constante, captcha o bloqueo por IP/UA → **bloqueo** (Paso 4, no intentes saltarlo).
- 5xx o timeouts en todas las URLs → **caída**: comenta `[diagnóstico]` y deja que lo
  coja un `[retry]` en la próxima ejecución (como mucho 2 más).
- Responde bien → sigue con 3b.

### 3b. Reproducir sin base de datos

```bash
env -u SUPABASE_DB_URL -u DATABASE_URL PYTHONPATH=. timeout 1500 \
  python3 -m municipio run --municipio <slug> --step <failed_step>
```

Usa `failed_step` si es `proyectos_update` o `licencias_update`. Si es
`schedule_timeout`, `empty_output` u otro, prueba `proyectos_update` y luego
`licencias_update`. Mira `output/municipios/<slug>/`.

- **Funciona y devuelve filas** → el fallo fue puntual. Comenta `[diagnóstico]` con lo
  que viste y lanza ya su refresh forzado como en el Paso 2 (cuenta dentro del límite
  de 6 municipios de la ejecución), aunque ya lleve 2 `[retry]`.
- **Error de código** (excepción en el adapter) → arréglalo (3d).
- **0 filas** (`empty_output`) → casi siempre cambió el HTML, la URL o la paginación.
  Compara el HTML actual con lo que espera el adapter y arréglalo (3d).
- **Muy lento** (timeout) → revisa si la paginación creció o el adapter recorre todo el
  histórico. Arreglos válidos: limitar páginas en `update`, pedir solo lo reciente,
  quitar peticiones de detalle innecesarias, o subir `schedule.timeout_minutes` en el
  manifest (máximo 90) si de verdad necesita más tiempo.
- **Error de base de datos** (`category=database`) → no es del municipio. Si el reintento
  ya falló 2 veces, escala (Paso 4).

### 3c. Portal retirado

PR que desactiva el refresh, sin borrar el adapter:

```yaml
schedule:
  enabled: false
  notes: "Portal retirado <fecha>: <motivo breve y URL comprobada>"
```

### 3d. Abrir la PR

```bash
git checkout -b automation/dlq-<slug>
# cambios solo en data/municipios/<slug>/** y municipio/adapters/<adapter>.py
env -u SUPABASE_DB_URL -u DATABASE_URL PYTHONPATH=. python3 -m municipio run --municipio <slug> --step proyectos_update
env -u SUPABASE_DB_URL -u DATABASE_URL PYTHONPATH=. python3 -m municipio run --municipio <slug> --step licencias_update
python3 -m unittest discover -s municipio -t . -p 'test_*.py' 2>&1 | tail -5
git add data/municipios/<slug> municipio/adapters/<adapter>.py
git commit -m "fix(municipio): recuperar <Nombre> de la cola de fallos"
git push -u origin HEAD
gh pr create --base main --label municipio-dlq \
  --title "fix(municipio): recuperar <Nombre> de la cola de fallos" \
  --body "Closes #<issue>

## Fallo
<category> en <failed_step>: <error resumido>

## Causa
<qué cambió en el portal o en el adapter>

## Arreglo
<qué hace el cambio>

## Prueba local (sin base de datos)
- proyectos_update: N filas
- licencias_update: M filas

Tras el merge, la automation lanza un refresh forzado y cierra el issue si sale de la cola."
```

Comenta en el issue: `[pr] #<n> <url>`.

Si con el arreglo el scraper sigue sin devolver filas, **no abras la PR**: escala.

---

## Paso 4 — Escalar

Comenta `[escalado] <motivo concreto, qué probaste y qué haría falta>` y añade el label
`needs-human`. Casos típicos: bloqueo anti-bot, cambio que exige tocar código compartido,
error de base de datos que se repite, portal que ahora exige login, o 2 PRs mergeadas sin
que el municipio salga de la cola.

---

## Resumen final de la ejecución

Termina con una tabla:

| slug | estado | acción | enlace |
|------|--------|--------|--------|

y una línea: `En cola: N · reintentados: R · PR: 0/1 · escalados: E · recuperados: C`.
