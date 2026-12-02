# Producción web

La web se despliega desde `web/` como proyecto Next.js en Vercel. El build de
producción usa `web/vercel.json` (`NEXT_PUBLIC_EDITION=public`, `SKIP_BUILD_DATA=1`);
los ficheros de datos (`/data/*.json|geojson`) no están en git ni en el deploy:
viven en Supabase Storage (ver «Datos web en Supabase Storage»).

## Estado actual (revisión 2026-05-28)

| Componente | Estado | Notas |
| --- | --- | --- |
| Repo GitHub | OK | `PabloMoran23/homes-bocm`, rama `main` |
| Vercel proyecto | OK | `homes-bocm`, root `web/` |
| URL producción | OK | https://homes-urbanismo.es (alias https://homes-bocm.vercel.app) |
| Env Vercel (Production) | OK | `NEXT_PUBLIC_SUPABASE_*`, `NEXT_PUBLIC_EDITION`, `SKIP_BUILD_DATA` |
| `NEXT_PUBLIC_SITE_URL` | OK | `https://homes-urbanismo.es` |
| DNS Hostinger | Pendiente | Registros A → `76.76.21.21` (ver abajo) |
| GitHub `SUPABASE_DB_URL` | OK | Workflow refresh |
| Release baseline datos | OK | Tag `web-data-baseline` → `poc-bocm-web-baseline.tgz` |
| Workflow refresh | OK | Último éxito 2026-05-25; lunes 01:23 UTC |
| Build local `build:public` | OK | `npm run verify:production` en `web/` |

### Rutas públicas (edición `public`)

| Ruta | Uso |
| --- | --- |
| `/` | Landing |
| `/explore` | Mapa unificado Madrid |
| `/boletin` | Tu zona |
| `/madrid/estadisticas`, `/estadisticas` | Panel estadísticas |
| `/proyecto/[id]`, `/ubicacion/[ndp]` | Fichas |
| `/madrid` | Redirige a `/explore` |
| `/madrid/bocm`, `/madrid/sigma`, `/madrid/licencias` | Bloqueadas → «en desarrollo» (vistas legacy) |
| `/planes`, `/fuentes`, `/admin` | Bloqueadas → «en desarrollo» |

APIs en público: `/api/boletin-area`, `/api/geocode-address`, `/api/nti-asset`.

## Despliegue

Producción se publica exclusivamente mediante la integración de GitHub con Vercel,
desde la última versión de `main`. Todo cambio de código o datos debe estar
commiteado, validado e integrado en GitHub antes de publicar. No se permiten
uploads locales, despliegues por CLI ni promociones o redeploys de versiones
anteriores. Antes del push se revisan los cambios locales pendientes y la versión
publicada para evitar perder trabajo. Después se verifica el commit de GitHub
asociado al despliegue y el resultado en el dominio público. Véase `AGENTS.md`.

1. Repo conectado en Vercel, **Root Directory** = `web`.
2. Variables en Vercel (Production):
   - `NEXT_PUBLIC_SUPABASE_URL` → proyecto `rjwcmbllrzqvsbgaajmp`
   - `NEXT_PUBLIC_SUPABASE_ANON_KEY`
   - Opcional al tener dominio: `NEXT_PUBLIC_SITE_URL=https://tu-dominio.es`
3. Deploy automático en cada push a `main`, salvo cambios **solo** de pipeline
   municipio (adapters, `data/municipios/`, cola):
   `web/scripts/vercel-should-build.sh` + `ignoreCommand` en `vercel.json` omiten el build.

Las previews comparan toda la rama con su ancestro común con `main`, incluso
cuando Vercel no proporciona `VERCEL_GIT_PREVIOUS_SHA` en la primera preview.
En producción se compara el merge/squash con su primer padre: un merge que solo
toca scrapers no debe publicar cambios web de merges anteriores omitidos.
El script recupera el historial necesario en clones superficiales, incluso
cuando Vercel elimina `origin`: usa la URL pública del repositorio de GitHub.
Si no puede verificar los cambios de una preview, omite el build con un motivo
explícito, en lugar de desplegar por defecto. `[skip deploy]` omite siempre el build.

Una rama antigua conserva su propia versión del filtro: debe incorporar `main`
para aplicar estas reglas a nuevas previews. Los merges en `main` usan el filtro
actualizado. La regresión se comprueba en `check-vercel-build-filter.yml`.

`vercel.json` fija edición pública y omite `build-data` en Vercel. Los JSON/GeoJSON
se leen en tiempo de ejecución del release vivo en Supabase Storage; publicar
datos no requiere commit ni deploy.

## Datos web en Supabase Storage

Bucket público `web-data` (migración `20261126170000_web_data_storage.sql`):

| Ruta | Contenido | Caché |
| --- | --- | --- |
| `objects/<sha256>.<ext>` | cuerpo de cada fichero, direccionado por contenido (no se reescribe) | 5 min (llega al navegador vía `/data/*`) |
| `manifests/<versión>.json` | lista nombre → objeto de cada release | 1 año |
| `manifest.json` | release vivo | 60 s |

- **Publicar:** `npm run publish-data` (CI, con `SUPABASE_SERVICE_ROLE_KEY`). Solo
  sube los ficheros cuyos bytes cambian; los que no están en local conservan su
  versión publicada, así que un export parcial (p. ej. solo `sitemap-projects.json`)
  es válido. `manifest.json` se escribe al final: los lectores ven el release
  anterior o el nuevo, nunca una mezcla. Conserva los 5 últimos releases y borra
  los objetos que ya no referencia ninguno. Cada release queda en
  `homes.web_data_release`.
- **Navegador:** sigue pidiendo `/data/<fichero>`. `middleware.ts` lo reescribe al
  objeto vivo en Storage; Vercel lo comprime y lo cachea en CDN 5 min
  (`vercel.json`, cabeceras de `/data/*`). Un release nuevo se ve en ≤ 10 min.
- **Servidor:** `fetchStaticJson()` (lib/fetch-static-json.ts) lee el disco si
  hay copia local y si no el objeto vivo en Storage. Las páginas ISR recogen el
  release nuevo en su siguiente revalidación.
- **Base de datos:** ninguna petición web consulta Postgres para estos ficheros.
- **Local:** `npm run pull-data` descarga el release vivo a `public/data/`;
  `npm run build-data` lo regenera. En `next dev` se sirve la copia local
  (`WEB_DATA_SOURCE=storage` fuerza Storage).
- **Siembra / rollback:** lanzar *Refresh web data* a mano con `seed_from_ref`
  = un commit que tenga `web/public/data/` publica esos ficheros como release vivo.

### Dominio propio · homes-urbanismo.es (Hostinger)

Dominio añadido en Vercel al proyecto `homes-bocm`. `NEXT_PUBLIC_SITE_URL=https://homes-urbanismo.es`.

En **Hostinger → DNS / Zona DNS** del dominio, crea o edita:

| Tipo | Nombre | Valor | TTL |
| --- | --- | --- | --- |
| **A** | `@` (raíz) | `76.76.21.21` | 300–3600 |
| **A** | `www` | `76.76.21.21` | 300–3600 |

Alternativa: nameservers del dominio a `ns1.vercel-dns.com` y `ns2.vercel-dns.com` (Vercel gestiona todo el DNS).

Tras propagar (minutos–48 h):

1. Vercel marcará el dominio como válido (email de confirmación).
2. HTTPS se provisiona solo.
3. Comprueba https://homes-urbanismo.es y https://www.homes-urbanismo.es

En Vercel → Domains puedes redirigir `www` → raíz si prefieres una sola URL canónica.

## Verificación antes de publicar cambios

```bash
cd web
npm run verify:production   # datos + build public
```

Solo build rápido:

```bash
cd web
NEXT_PUBLIC_EDITION=public SKIP_BUILD_DATA=1 npm run build
```

## Refresco programado de datos

Workflow `.github/workflows/refresh-web-data.yml`, lanzado por pg_cron (jobs `gh-refresh-web-data*`): cada **lunes** `01:23 UTC`
(~02:23 en Madrid en invierno); también manual (`workflow_dispatch`).

### Quién lanza los workflows programados

Ningún workflow lleva `schedule`: el de GitHub es «best effort» y en noviembre
de 2026 lanzaba menos de la mitad de las corridas, hasta dejar de lanzar
ninguna. Los lanza pg_cron pidiendo un `workflow_dispatch` a la API de GitHub
con pg_net (`homes.github_disparar`, migración
`20261206010000_disparador_workflows_github.sql`):

| Job de pg_cron | Workflow | Hora (UTC) |
| --- | --- | --- |
| `gh-refresh-municipios` | `refresh-municipios.yml` | cada 2 h, minuto 41 |
| `gh-radar-fuentes` | `radar-fuentes.yml` | 05:53 |
| `gh-refresh-web-data` / `-17` | `refresh-web-data.yml` | lunes y día 17, 01:23 |

- **Token:** fine-grained PAT con acceso solo a este repo y permiso
  *Actions: Read and write*, en Vault con el nombre `github_dispatch_token`.
  Para crearlo o renovarlo (caduca), en el SQL editor de Supabase:
  `SELECT vault.create_secret('<token>', 'github_dispatch_token', 'Lanzar workflows de homes-bocm');`
  o, si ya existe, `SELECT vault.update_secret(id, '<token>') FROM vault.secrets WHERE name = 'github_dispatch_token';`
- **Control:** cada lanzamiento queda en `homes.github_disparo` con el código
  de respuesta de GitHub (2xx = aceptado). `gh-disparo-comprobar` (:50) lo
  anota y `gh-disparo-alerta` (:52) sale como `failed` en
  `cron.job_run_details` cada hora mientras haya algún fallo en las últimas
  24 h (token caducado o ausente, sin permiso…). Nadie recibe un aviso: hay
  que mirarlo.

Versión operativa actual: no descarga BOCM nuevos con LLM ni recalcula
`link_licencia_sigma` en cada run.

### Frecuencia por dataset

| Dataset | Frecuencia | Qué hace |
| --- | --- | --- |
| SIGMA (Ayto. Madrid) | Semanal (lunes) | Descarga + upsert catálogo y geometrías |
| Licencias urbanísticas y declaraciones responsables | Semanal (lunes), día 17 UTC o manual | CSV actuales desde 2023 → JSONL → Supabase y web |
| Datos web (`/data/*`) | Semanal | `npm run build-data` scope `madrid-public` → Supabase Storage |

Cada ejecución programada descarga los conjuntos `640505` (licencias otorgadas)
y `133556` (declaraciones responsables), que sustituyen al retirado `300193`.
El histórico anterior a 2023 se conserva; los registros desde 2023 se reemplazan
por el snapshot actual completo para evitar duplicarlos con el conjunto retirado.
Las declaraciones se fechan por alta, sin inventar concesión. Las coordenadas
del histórico se reutilizan por NDP; los edificios nuevos sin coordenadas siguen
en las estadísticas aunque no se dibujen en el mapa. Las particiones web de
licencias se construyen desde ese JSONL, también en builds con Supabase, para
no reintroducir filas del conjunto retirado conservadas en la base histórica.
Así una descarga fallida vuelve a intentarse la semana siguiente. En ejecución
manual se puede usar `refresh_licencias=false` para reexportar la caché.
Una descarga fallida, vacía o inválida termina con error y conserva el JSONL y
resumen anteriores. La conexión a Supabase se comprueba antes de scrapear;
las conexiones, consultas y pasos tienen límites de tiempo. Solo se guarda
la caché de una ejecución completa con éxito.

Recarga completa de licencias (solo manual):

```bash
python3 -m sector_geometry.madrid_licencias_download --current
python3 -m municipio run --municipio madrid --step licencias_update
python3 -m municipio run --municipio madrid --step sync_supabase
```

Flujo del job:

1. Restaura cache `output/` (o release `web-data-baseline`).
2. `npm run pull-data`: parte del release vivo (varios exports leen los ficheros previos).
3. Refresca SIGMA; licencias si toca.
4. Sync a Supabase (`SUPABASE_DB_URL`).
5. `npm run build-data` en `web/`.
6. Verifica `madrid-dashboard-stats.json` y `npm run build` (public, con los asserts de datos).
7. `npm run publish-data` → Supabase Storage; registra el release. Sin commit ni deploy.

`/madrid/estadisticas` lee JSON del release vivo; no consulta Postgres.

## Secretos GitHub

| Secreto / variable | Obligatorio | Uso |
| --- | --- | --- |
| `SUPABASE_DB_URL` | Sí | Sync Postgres en refresh |
| `SUPABASE_SERVICE_ROLE_KEY` | Sí | Publicar datos web en Storage (bucket `web-data`) |
| `SUPABASE_URL` (variable) | No | Se deduce del usuario del pooler en `SUPABASE_DB_URL` |
| `DATA_SNAPSHOT_URL` | No | Bootstrap inicial `output/` |
| `DATA_SNAPSHOT_RELEASE_TAG` | No | Default `web-data-baseline` |

## Bootstrap inicial

Si cache de Actions vacía y no hay snapshot, el job falla (evita dataset vacío).

1. Subir `.tar.gz` con carpeta `output/` (incl. `history_parsed_incremental.csv`).
2. Publicar como release `web-data-baseline` **o** `DATA_SNAPSHOT_URL` temporal.
3. Lanzar workflow manual; retirar URL si no la necesitáis.

## Supabase

Proyecto de producción: ver `docs/supabase-setup.md` y `.env.example` (ref
`rjwcmbllrzqvsbgaajmp`). Esquema `homes` expuesto en API; RPC para fichas y boletín.
