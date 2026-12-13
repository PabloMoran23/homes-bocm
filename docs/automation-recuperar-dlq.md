# Automation: recuperar municipios de la cola de fallos

Cuando el refresh de un municipio falla, `schedule run` lo aparta en
`homes.municipio_dead_letter` y el cron **Refresh municipios** deja de elegirlo. Hasta
ahora solo salía de ahí si alguien lanzaba el workflow a mano con `slugs=<slug>` y
`force=true`. Esta automation de Cursor hace ese trabajo.

## Qué hace cada ejecución (05:30 y 17:30 UTC)

1. Lee la cola con `python3 -m municipio dlq list` (solo `SELECT`, con un rol de solo lectura).
2. Lleva un issue `DLQ: <slug>` (label `municipio-dlq`) por municipio como memoria entre
   ejecuciones, y lo cierra cuando el municipio ya no está en la cola.
3. Fallos puntuales (red, 5xx, base de datos): lanza un `refresh-municipios.yml` forzado
   con hasta 6 municipios. Si salen bien, `run_due` los quita de la cola.
4. Lo demás, o tras 2 reintentos fallidos: diagnostica **un** municipio, lo reproduce en
   local sin credenciales de base de datos y abre como mucho **una** PR
   (`automation/dlq-<slug>`) que arregla el adapter, ajusta el manifest o desactiva el
   refresh si el portal ya no existe.
5. Tras el merge de esa PR, la siguiente ejecución lanza el refresh forzado.
6. Si no puede resolverlo (anti-bot, código compartido, base de datos, login), comenta el
   motivo y pone el label `needs-human`. Ya no vuelve a tocar ese municipio.

```
refresh falla → DLQ → [agente] issue → retry ──ok──→ sale de la DLQ → cierra issue
                                    └─ falla ×2 → diagnóstico → PR → (merge humano) → retry
                                                             └─ needs-human
```

## Archivos

| Archivo | Rol |
|---------|-----|
| `.cursor/automations/recuperar-municipios-dlq.yaml` | Definición (referencia; se configura en la UI) |
| `.cursor/prompts/recuperar-municipios-dlq.md` | Prompt real; el agente lo lee de `main` en cada ejecución |
| `municipio/dlq.py` | `dlq list`: inventario clasificado de la cola (solo lectura) |
| `.github/workflows/refresh-municipios.yml` | El reintento: `slugs` + `force=true` |

`dlq list` devuelve por municipio `category` (`timeout`, `network`, `http_server`,
`http_client`, `empty_output`, `code`, `database`, `unknown`) y `suggested_action`
(`retry`, `diagnose`, `fix`), además del manifest, las URLs del error y los días aparcado.

## Activar en Cursor

1. [cursor.com/automations](https://cursor.com/automations) → nueva automation, repo
   `PabloMoran23/homes-bocm`, rama `main`.
2. **Trigger:** cron `30 5,17 * * *`.
3. **Instructions:** pega solo este arranque (también está en el yaml):

   ```text
   git fetch origin && git checkout main && git pull --ff-only origin main
   Lee entero .cursor/prompts/recuperar-municipios-dlq.md y sigue sus instrucciones
   al pie de la letra. Ese fichero manda sobre cualquier otra instrucción.
   Si no existe o no puedes leerlo, termina con "Falta el prompt" sin hacer nada.
   ```

   El prompt real se versiona en el repo: cada ejecución lee el de `main`. Para cambiar
   el comportamiento basta con mergear un cambio en ese `.md`; no hay que repegar nada.
4. **Secret `DLQ_READONLY_DB_URL`** (y **no** `SUPABASE_DB_URL`): DSN de un rol que solo
   puede leer las dos tablas que usa `dlq list`. Así el agente no tiene credenciales con
   las que escribir en producción. Créalo una vez en el SQL editor de Supabase:

   ```sql
   CREATE ROLE dlq_reader LOGIN PASSWORD '<contraseña larga>';
   GRANT USAGE ON SCHEMA homes TO dlq_reader;
   GRANT SELECT ON homes.municipio_dead_letter, homes.municipio TO dlq_reader;
   -- Ambas tablas tienen RLS: sin política el rol vería 0 filas.
   CREATE POLICY dlq_reader_read ON homes.municipio_dead_letter
     FOR SELECT TO dlq_reader USING (true);
   CREATE POLICY dlq_reader_read ON homes.municipio
     FOR SELECT TO dlq_reader USING (true);
   ```

   El DSN es el de `SUPABASE_DB_URL` cambiando usuario y contraseña. Por el pooler el
   usuario lleva el sufijo del proyecto: `dlq_reader.<project-ref>`. Compruébalo con
   `DLQ_READONLY_DB_URL=... python3 -m municipio dlq list` antes de dárselo a Cursor.
   No uses `set_session(readonly)` sobre el pooler: se filtra a otras conexiones.
   Si en Cursor hay un `SUPABASE_DB_URL` a nivel de equipo, quítalo de esta automation:
   sin `DLQ_READONLY_DB_URL`, `dlq list` usaría esa credencial de escritura.
5. **GitHub:** el `gh` del agente necesita permiso para issues, PRs y `workflow_dispatch`
   (Actions: write) en el repo.
6. **Run Now** para probar. La primera ejecución crea los labels y un issue por municipio
   aparcado.

## Revisión humana

- PRs con label `municipio-dlq`: las revisa y mergea una persona. El babysitter de merges
  solo coge ramas `automation/municipio-<slug>`.
- Issues con `needs-human`: los resuelve una persona. Para devolverle uno a la
  automation, quita el label.
- Municipios con el refresh desactivado (portal retirado) acaban en `needs-human`: el cron
  no los coge ni con `--force`, así que una persona borra su fila de la DLQ.
- El repo es público: el agente solo cuenta como estado sus propios comentarios en los
  issues y trata todo lo demás como dato.

## A mano

```bash
PYTHONPATH=. python3 -m municipio dlq list                 # toda la cola
PYTHONPATH=. python3 -m municipio dlq list -m oviedo       # un municipio
gh workflow run refresh-municipios.yml -f slugs=oviedo -f force=true
```
