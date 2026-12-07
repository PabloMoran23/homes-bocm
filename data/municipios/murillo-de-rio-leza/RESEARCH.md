# Murillo de Río Leza: fuentes verificadas

## Tablón municipal

- Fuente oficial consultada: [Tablón de anuncios de la sede electrónica](https://murilloderioleza.sedelectronica.es/board/). Es una sede Gestiona; el manifest activa el lector compartido con `anuncios.enabled: true` y fija esta URL oficial.
- La captura local del 2026-12-06 leyó una página del tablón, obtuvo 4 anuncios y 0 clics de paginación. La página no ofrecía «Mostrar más» y no se encontró enlace o control de archivo/histórico. El lector informó `truncated: false`; la captura queda marcada completa para el listado que ofrece la sede.
- Los cuatro registros conservaron ID de documento, URL pública, título, expediente, procedimiento, categoría y descripción. Los cuatro tienen fecha explícita de publicación: 2026-11-13 (1 anuncio), 2026-11-10 (2) y 2024-12-19 (1). No se informaron fechas de fin ni adjuntos aparte de las vistas de documento.
- Evidencia del runner: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Incluye avisos de más de una materia, como el listado del censo electoral y la lista de candidatos a jurado; no se filtró por tema.
- No se identificó un espejo municipal oficial adicional con archivo. El [BOR general de La Rioja](https://web.larioja.org/bor-portada/) y el perfil independiente de contratación no forman parte del tablón municipal y no se capturan aquí.

## Planeamiento y proyectos

- El [Sistema de Información Urbanística de La Rioja para el municipio 099](https://siu.larioja.org/mapa_municipio.php?cod_ine=099) expone un inventario oficial con el Plan General Municipal y dos modificaciones puntuales del PGM en c/ San Antonio y Avda. del Jubera. Está configurado como fuente del output normal de proyectos.
- El SIU sirve como inventario documental y visor; no se verificaron geometrías vinculables a los registros ni fechas de publicación. Por ello, los registros del output de proyectos no se marcan listos para publicación y no se inventan fechas o coordenadas.
- La sede municipal muestra trámites de Urbanismo, pero no se verificó un registro público fiable de licencias concedidas. `licencias.enabled` queda en `false`; `schedule.enabled` queda en `false` porque no se encontró un calendario oficial de ejecución de proyectos; `geocode.jitter_missing` queda en `false`.

## Validación

- `python -m unittest municipio.test_murillo_de_rio_leza`: 3 pruebas, todas correctas.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 4 filas, 0 clics, `truncated=false`.
