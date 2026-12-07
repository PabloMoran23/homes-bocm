# Atzeneta d'Albaida: fuentes municipales

## Tablón y cobertura de anuncios

Fuente municipal oficial: [Sede electrónica de Atzeneta d'Albaida](https://atzenetadalbaida.sede.dival.es/), cuyo aviso legal identifica al Ayuntamiento como titular. El tablón es [Anuncios publicados](https://atzenetadalbaida.sede.dival.es/tablondeanuncios/default.aspx). También ofrece el [RSS municipal](https://atzenetadalbaida.sede.dival.es/tablondeanuncios/tablon_rss.aspx) y el [histórico público de anuncios retirados](https://atzenetadalbaida.sede.dival.es/tablondeanuncios/default.aspx?pub=false).

Captura en solo lectura el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir = evidence/`:

- Listado actual: 1 página, 13 avisos.
- RSS: 1 feed, 13 entradas; corresponde al mismo tablón actual y sus identificadores se deduplican con el listado.
- Histórico de retirados: la página 1 muestra 30 avisos y anuncia 7 páginas en total. Se intentó la selección pública de la página 2 mediante el formulario Web Forms. La respuesta HTTP 200 volvió a mostrar los mismos 30 identificadores de la página 1; por tanto, no se atribuyó completitud al archivo.
- Fichas públicas: 43/43 páginas de detalle recuperadas para la unión disponible de 13 avisos actuales y 30 históricos de la primera página. Total escrito: 43 anuncios únicos, IDs `sedipualba-46003-<código de anuncio>`. `anuncios_state.json` registra `complete: false` y el lector devuelve `truncated: true` por las seis páginas históricas que no se pudieron recorrer.
- El espejo accesible enlazado desde las fichas, `https://eadmin--dipualba--es.accesible.inclusite.com/tablondeanuncios/default.aspx?entidad=46003&pub=false`, devolvió HTTP 502 al comprobarlo; no se usó como fuente de datos.

Metadatos observados en los 43 avisos: fecha de inicio/exposición explícita en 43 (rango 2022-05-12 a 2026-12-03); fecha de fin del rango en 30; sello de tiempo con fecha en 43; adjuntos en 43; descripción en 7; expediente en 1. La página pública no muestra campos propios por aviso para categoría o procedimiento, así que esos valores se dejan ausentes. No se asignaron fechas no publicadas. El aviso y sus adjuntos mantienen URL oficial directa.

Los documentos de evidencia de esta lectura están en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/source/` (listados, RSS, respuesta de paginación y fichas individuales). Las convocatorias de empleo, anuncios de pleno, ayudas, ordenanzas, avisos de urbanismo y demás asuntos se capturan sin filtrar por materia.

La sede también remite a la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/wps/portal/plataforma), que es un servicio de contratación separado; no forma parte del tablón municipal y no se considera un hueco de esta captura.

## Planeamiento y proyectos

La sede municipal publicó avisos de planeamiento que permiten mantener una salida de proyectos distinta de la captura completa de anuncios. El lector de proyectos extrajo dos registros del material municipal recuperado: la información pública del texto refundido del PGOU (anuncio 77953, exposición desde 2026-05-07) y la modificación puntual núm. 10 de las NNSS (anuncio 34238, exposición desde 2022-05-12). Ambos están en `evidence/proyectos.jsonl`; no hay geometría comprobada y `publication_ready` queda en `false`.

El aviso del PGOU se puede verificar también en el [DOGV de 2026-05-11](https://dogv.gva.es/datos/2026/05/11/pdf/2026_11386_es.pdf), que remite a la página municipal de [información pública del planeamiento](https://www.atzenetadalbaida.es/va/pagina/informacio-publica). Esa página municipal agotó el tiempo de conexión en la comprobación en vivo. El DOGV se cita como referencia urbanística, no como una fuente de captura adicional de anuncios, porque el boletín provincial/autonómico general queda fuera del alcance del tablón municipal.

La salida de proyectos es parcial por la misma limitación del archivo público: se limita a los avisos urbanísticos presentes en los listados accesibles. `licencias.enabled` y `schedule.enabled` quedan desactivados; no se verificó un registro público fiable de licencias ni una fuente oficial de agenda programada.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_atzeneta_d_albaida` ejecuta 3 pruebas correctamente, incluidas una convocatoria no urbanística y una unión de dos páginas simuladas.
