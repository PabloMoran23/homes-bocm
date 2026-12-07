# Dosbarrios (45059): investigación de fuentes

Fecha de comprobación: 2026-12-06. Lectura pública, sin autenticación ni escrituras.

## Fuentes de anuncios

- Tablón oficial de la sede electrónica Gestiona: <https://dosbarrios.sedelectronica.es/board/>. Capturado con el lector compartido `municipio.gestiona_board.read_board` a través de `municipio.anuncios_runner.update`.
- Inicio de la sede: <https://dosbarrios.sedelectronica.es/info.0>. La página presenta el Tablón de anuncios y un control «Más publicaciones»; abre la misma colección del tablón. No se encontró una URL o archivo histórico municipal separado. La respuesta viva de `/board/` mostró cuatro filas y no ofreció control «Mostrar más»; por ello se recorrió una página, cero clics y estado completo para el tablón vigente expuesto por la sede.
- La web municipal <https://dosbarrios.com/> también enlaza «Bandos», «Actas de Plenos», «Sede Electrónica» y «Noticias». En esta comprobación la página raíz devolvió HTTP 403 (Forbidden), de modo que no fue posible verificar si «Bandos» o las actas contienen un segundo archivo oficial municipal accesible. Esta limitación está documentada; las páginas de noticias no se tratan como tablón oficial.
- El canal «Dosbarrios Informa» de Bandomovil (<https://www.bandomovil.com/dosbarrios>) es un canal de comunicaciones municipales de utilidad, pero no se identificó como tablón o boletín oficial y no sustituye al tablón Gestiona.

No se capturó el BOP de Toledo como fuente independiente: es el boletín provincial general, fuera del alcance de la captura municipal. Tampoco se incorporó la Plataforma de Contratación del Sector Público; los anuncios de contratación que estén publicados en el tablón municipal sí se capturan allí sin filtro.

## Captura y campos observados

Captura local requerida: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Resultado `status=ok`, 4 avisos, `clicks=0`, `truncated=false`, `complete=true`, todos con `clase=pendiente`. Los cuatro IDs son estables de Gestiona (hash de sede + UUID del documento). Cada fila incluye URL HTTPS del documento, título, expediente, procedimiento, categoría original, descripción y fecha de publicación documentada. No se devolvieron fechas de fin ni enlaces de adjuntos separados en las filas de la tabla.

Fechas y metadatos expuestos en la lectura del 2026-12-06:

| Fecha | Título | Expediente | Procedimiento | Categoría | Descripción |
|---|---|---|---|---|---|
| 2026-11-17 | DECRETO 2026-0789 [Resolución de Alcaldía de Nombramiento] | 129/2026 | Selecciones de Personal y Provisiones de Puestos | Anuncios | Resolución nombramiento Auxiliar Administrativo |
| 2026-11-13 | ACTA Nº 8_signed_signed | 129/2026 | Selecciones de Personal y Provisiones de Puestos | Anuncios | ACTA Nº 8 DEL TRIBUNAL DEL PROCESO SELECTIVO PARA LA PROVISIÓN DE UNA PLAZA DE AUXILIAR ADMINISTRATIVO. |
| 2026-06-24 | Anuncio de cobranza relativo a los recibos del Impuesto sobre Actividades Económicas de 2026 | 72/2026 | Certificados o Informes | Anuncios | Anuncio de cobranza relativo a los recibos del I.A.E. 2026 |
| 2025-05-22 | Información DUS 5000 | 286/2024 | Contrataciones | Ayudas y Subvenciones | Información DUS 5000 (PRTR, Fondos NextGenerationEU) |

La cobertura de la sede es la del tablón vigente que expone en esta visita. No se puede afirmar que incluya anuncios retirados o históricos que no estén publicados actualmente. El sitio municipal devolvió 403 y no permitió comprobar si tiene un segundo archivo de bandos/actas.

## Planeamiento y configuración

Se revisó el contenido municipal y la sede pública; no se verificó un inventario o feed oficial fiable y actual de instrumentos/proyectos de planeamiento que permita capturas normales de proyectos. Por eso `proyectos.enabled=false`. Esta decisión no afecta a los anuncios, incluidos los que traten de urbanismo. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`.

Provincia: Toledo. Comunidad autónoma: Castilla-La Mancha (`castilla-la-mancha`). Código INE exacto: `45059`.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_dosbarrios` pasa los dos tests: captura de aviso no urbanístico y recorrido paginado simulado del lector compartido.
