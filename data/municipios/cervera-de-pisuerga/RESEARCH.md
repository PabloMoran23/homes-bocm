# Cervera de Pisuerga: fuentes oficiales

## Tablón municipal

- Fuente principal: [Tablón de anuncios de la sede electrónica](https://cerveradepisuerga.sedelectronica.es/board/).
- La sede municipal oficial es Gestiona (`cerveradepisuerga.sedelectronica.es`). El manifest activa el lector compartido `municipio.gestiona_board`; no hay filtro por categoría, tema o fecha. Cada fila conserva el título, URL oficial de vista previa, fecha de publicación documentada, expediente, procedimiento, categoría y descripción que expone la tabla.
- La sede presenta un botón «Más publicaciones» cuando existe otra página de listado. El lector compartido sigue las llamadas Wicket de la sesión y marca la captura incompleta si falla o se detiene antes del final.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, ejecutada por `municipio.anuncios_runner.update` el 2026-12-06. Resultado: 19 anuncios; una página inicial consultada, 0 llamadas de paginación, `complete: true`, `truncated: false`. Las fechas que la fuente documentó abarcan de 2010-09-03 a 2026-12-04. Se preservan categorías originales como «Anuncios», «Ayudas y Subvenciones» y «Ordenanzas y reglamentos», y procedimientos como «Procedimiento Genérico», «Disposiciones Normativas», «Concesión de Subvenciones» y «Otros». La captura incluye, entre otros, un aviso de cacería y una consulta pública de ordenanza; no se limita a urbanismo.
- La sede ofrece el listado visible y paginado, pero no se verificó un archivo histórico independiente. La captura completa se refiere a todas las filas que el tablón expuso durante esta lectura. No se halló un segundo tablón municipal oficial en el portal web municipal ni una réplica dedicada alojada por la Diputación.
- La web municipal [cerveradepisuerga.org](https://cerveradepisuerga.org/) enlaza la sede como servicio institucional. Su página raíz respondió con acceso denegado en la consulta directa; no se usa como sustituto del tablón de la sede. El [directorio de la Diputación de Palencia](https://www.diputaciondepalencia.es/edificio/ayuntamiento-cervera-pisuerga) es solo una ficha institucional, no una réplica de anuncios.
- No se incorpora el BOP de Palencia general ni la plataforma independiente de contratación, conforme al alcance municipal solicitado. Pueden servir como referencias aparte, pero no son el tablón dedicado capturado aquí.

## Planeamiento, licencias y otros feeds

- La sede municipal muestra un enlace denominado «Revisión de las Normas Urbanísticas Municipales y Plan Especial de Conjunto Histórico». La documentación municipal en [urbanismo](https://cerveradepisuerga.es/index.php/ayuntamiento/urbanismo/) y documentos del [sitio municipal](https://cerveradepisuerga.es/files/2021/04/Memoria-Propuesta-Modificaci%C3%B3n-NNUU-Cervera_VERDE%C3%91A.pdf) dan contexto a actuaciones concretas, pero no se verificó un inventario actual y consultable de expedientes de planeamiento que permita una captura fiable como feed. Por ello `proyectos.enabled` queda en `false`; no se generan proyectos inventados. La sede seguirá capturando avisos de urbanismo que publique en su tablón.
- No se verificó un registro público fiable de licencias concedidas: `licencias.enabled: false`.
- No se configuró agenda: `schedule.enabled: false`. Las coordenadas ausentes no se alteran (`geocode.jitter_missing: false`).

## Validación

- `python -m unittest municipio.test_cervera_de_pisuerga`: pasó (1 test).
- El test simula dos páginas del contrato Gestiona e incluye un anuncio de empleo, fecha ISO, categoría y procedimiento. La lectura real produjo 19 filas sin paginación adicional y con estado completo.
