# Automation: recuperar municipios de la cola de fallos

Cuando el refresh de un municipio falla, `schedule run` lo aparta en
`homes.municipio_dead_letter` y el cron **Refresh municipios** deja de elegirlo. Solo
sale de ahí con un refresh forzado que termine bien (`slugs=<slug>`, `force=true`). Esta
automation de Cursor revisa la cola dos veces al día (05:30 y 17:30 UTC), relanza los
fallos puntuales, abre una PR cuando el adapter se ha roto y escala lo que no puede
resolver con el label `needs-human`.

La tarea completa está en `.cursor/prompts/recuperar-municipios-dlq.md`. Es un prompt, no
código: el agente usa sus propias herramientas (conector de Supabase, `gh`).

## Archivos

| Archivo | Rol |
|---------|-----|
| `.cursor/prompts/recuperar-municipios-dlq.md` | La tarea; el agente la lee de `main` en cada ejecución |
| `.cursor/automations/recuperar-municipios-dlq.yaml` | Definición (referencia; se configura en la UI) |
| `.github/workflows/refresh-municipios.yml` | El reintento: `slugs` + `force=true` |
| `municipio/dlq.py` | Opcional: `dlq list` clasifica la cola si hay `SUPABASE_DB_URL` |

## Activar en Cursor

1. [cursor.com/automations](https://cursor.com/automations) → nueva automation, repo
   `PabloMoran23/homes-bocm`, rama `main`.
2. **Trigger:** cron `30 5,17 * * *`.
3. **Instructions:** pega solo este arranque (también está en el yaml):

   ```text
   git fetch origin && git checkout main && git pull --ff-only origin main
   Lee entero .cursor/prompts/recuperar-municipios-dlq.md y sigue sus instrucciones.
   Si no existe o no puedes leerlo, termina con "Falta el prompt" sin hacer nada.
   ```

   Para cambiar la tarea basta con mergear un cambio en ese `.md`; no hay que repegar nada.
4. **Accesos:** el conector de Supabase y `gh` con permiso para issues, PRs y lanzar
   workflows.
5. **Run Now** para probar.

## Revisión humana

- PRs con label `municipio-dlq`: las revisa y mergea una persona.
- Issues con `needs-human`: los resuelve una persona. Para devolverle uno a la
  automation, quita el label.
- Municipios desactivados (portal retirado): el cron no los coge ni con `--force`, así que
  una persona borra su fila de la DLQ.

## A mano

```bash
PYTHONPATH=. python3 -m municipio dlq list                 # toda la cola (con SUPABASE_DB_URL)
gh workflow run refresh-municipios.yml -f slugs=oviedo -f force=true
```
