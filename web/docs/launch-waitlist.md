# Seguimiento de proyecto y avisos anteriores

> **Desde el 2/12/2026, «Seguir» en la ficha usa la cuenta.** El botón (cabecera, documentos y barra en móvil) ya no pide el correo: sin sesión abre el modal de acceso y vuelve a la ficha con `?seguir=<posición>`, que termina el alta. El proyecto se guarda en la cartera del radar con la acción `followItem` de `/api/radar/cuenta` (id de `homes.proyecto`, límite del plan: 3 en Gratis; si ya estaba, no se toca su etapa ni sus notas) y, si la cuenta tenía los avisos en «nunca», pasa a «semanal». La ficha no consulta la cuenta al cargar: el botón se ofrece siempre. Siempre se ofrece seguir el proyecto, también si está cerrado; el texto «Avísame de lo nuevo en…» ya no se usa en la ficha. La ficha deja de escribir en `homes_launch_waitlist`; lo que sigue debajo describe el sistema anterior y las filas ya guardadas.

En la ficha (`/proyecto/[id]`) la persona podía dejar su correo. El mismo formulario aparecía en la cabecera, al inicio de los documentos oficiales y al pie. En móvil, una barra fija abría el formulario. Solo pedía el correo. Después del alta, y en la misma confirmación, podía indicar por qué lo seguía. Esa respuesta era opcional.

Si el expediente seguía en tramitación, el título era «Sigue este proyecto» y el aviso, de un cambio de fase o de documentación nueva. Si el expediente estaba cerrado (archivado, caducado, anulado, firme o con aprobación definitiva) o era el plan general, el título era «Avísame de lo nuevo en [barrio, distrito o municipio]» y el aviso, de un proyecto nuevo o de un cambio de planeamiento en ese lugar.

El boletín y el dashboard conservan su formulario anterior. No envían correos.

## Datos

Se reutiliza `public.homes_launch_waitlist`. La clave sigue siendo correo + sección + proyecto, así que un mismo correo no crea dos altas del mismo proyecto y no reescribe la fila original.

Columnas nuevas, todas opcionales para no tocar las altas ya guardadas:

| Columna | Contenido |
| --- | --- |
| `context_key` | Id del proyecto (ya existía) |
| `municipio` | Municipio de la ficha, si se conoce |
| `posicion` | `cabecera`, `documentos`, `pie` o `barra` |
| `created_at` | Fecha del alta (ya existía; no cambia en un duplicado) |
| `referrer` | Web de origen, sin consulta ni fragmento. Vacío si entra directa o desde la propia web |
| `utm` | `utm_source`, `utm_medium`, `utm_campaign`, `utm_term`, `utm_content` si venían en la ficha |
| `segmento` | Respuesta opcional. Solo se rellena si aún estaba vacío |
| `aviso` | `proyecto` si el expediente sigue en tramitación; `zona` si está cerrado o es el plan general |
| `ambito` | Barrio, distrito o municipio que nombra el formulario. No cambia en un duplicado |

La versión del texto en altas nuevas de ficha es `seguir-proyecto-v1`. Las filas anteriores conservan `launch-notice-…`.

## Migración

Aplicar `supabase/migrations/20261127120000_seguir_proyecto.sql` **antes** de desplegar el código que envía los campos nuevos. Hasta entonces el alta responde error y no confirma el correo. La migración no borra filas ni envía correos.

`LAUNCH_WAITLIST_KEY` sigue igual: solo autoriza el registro. El navegador no lee la tabla.

## Analítica

Los eventos pasan por `/api/analytics` y el mismo marcado de bots (`traffic_type`: `admin`, `bot` o `unclassified`):

- `seguir_visto` — `posicion`, una vez por sesión y posición, cuando el formulario entra en pantalla
- `seguir_clic` — `posicion`
- `seguir_alta` — `posicion` y `proyecto`
- `seguir_segmento` — `valor`

Hay que aplicar la misma migración para que la tabla de analítica acepte esos nombres.

## Informe diario

En este repositorio no hay un informe diario de producto. La única tarea programada de analítica es la retención en pg_cron, que borra eventos de más de 12 meses (`homes.analytics_retencion()`). El panel `/admin/analitica` no es ese informe. La sección «Seguir proyecto» (vistas por posición, altas, tasas, ficha, municipio, segmento y top 10) queda para el informe operativo externo. No se añade aquí otro sistema ni Search Console.

## Privacidad

El formulario enlaza a `/privacidad`. En el repositorio no hay una política de privacidad, y la que pudiera publicarse fuera de aquí no está redactada para este uso (avisos de un proyecto o de novedades en un barrio o municipio). Hay que escribirla antes de recoger correos con el texto nuevo. No se ha redactado en este cambio.

## Comprobación

`node scripts/test-launch-waitlist.mjs` y `node scripts/test-seguir-proyecto.mjs`.
