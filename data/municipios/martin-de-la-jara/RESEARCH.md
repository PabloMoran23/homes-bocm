# Martín de la Jara (41062): anuncios y cobertura

## Fuentes oficiales comprobadas

- [Tablón de la Sede Electrónica municipal](https://martindelajara.sedelectronica.es/board/), enlazado desde la [Sede Electrónica](https://martindelajara.sedelectronica.es/info.0). Plataforma Gestiona; se captura mediante `municipio.gestiona_board.read_board`.
- [Tablón Electrónico de Edictos de Diputación de Sevilla, consulta municipal 41062](https://portalag.dipusevilla.es/tablon-1.0/do/entradaPublica?ine=41062). Es una sede de tablón específica del Ayuntamiento y, por tanto, se comprobó como espejo municipal. La consulta pública devolvió el mensaje «NO SE HAN ENCONTRADO ELEMENTOS» y paginador en página 1. El hostname histórico `sede.martindelajara.es` ya no resuelve; la URL provincial específica de 41062 responde públicamente.
- [Portal de Transparencia municipal](https://transparencia.martindelajara.es/es/), con información de urbanismo y documentos del PGOU. También se localizó el [PGOU vigente publicado por la Junta de Andalucía](https://www.juntadeandalucia.es/boja/2015/60/11). Estos son documentos normativos y páginas de transparencia, no un registro vivo fiable de expedientes/proyectos en tramitación; por ello `proyectos.enabled` permanece `false`.
- [Ayuntamiento](https://martindelajara.es/) y [Portal de Transparencia](https://transparencia.martindelajara.es/es/) aportan enlaces y documentos informativos, pero no se identificó un segundo listado de avisos activos que no fuera el tablón de la sede.

No se incorporó el BOP de Sevilla general ni la plataforma independiente de contratación local. Son fuentes generales/servicios separados, no tablones municipales dedicados.

## Captura en vivo

Lectura realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`.

- URL leída: `https://martindelajara.sedelectronica.es/board/`.
- Resultado: 10 avisos, 0 clics «Mostrar más», `truncated=false`, estado `complete=true`; resultado auxiliar: `status=ok`.
- Categorías originales: Anuncios (7), Órganos de gobierno (2), Bandos (1). Se mantuvieron todos, sin filtrar por categoría o tema; todos quedan `clase: pendiente`.
- Fechas explícitas de publicación: 2022-09-30 (2), 2026-02-04, 2026-06-19, 2026-06-25, 2026-07-14, 2026-09-18, 2026-10-09 (2) y 2026-12-04. Rango observado: 2022-09-30 a 2026-12-04.
- Los diez registros aportan título, URL de previsualización, UUID de documento, expediente, procedimiento, categoría, descripción y fecha de publicación. La página no muestra fecha de fin; no se añadieron fechas supuestas.
- El espejo provincial dedicado a este municipio respondió con cero elementos. El tablón Gestiona expuso 10 registros y ningún control de páginas adicionales; no hay archivo histórico navegable visible en el listado consultado. `complete=true` refleja el estado que informa el lector sobre ese listado accesible, no una afirmación de que el portal conserve avisos retirados.

## Comprobaciones locales

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_martin_de_la_jara` ejecutó 2 pruebas: conserva metadatos de un aviso de empleo (no urbanístico) y sigue una segunda página Wicket en una fixture determinista.

La captura JSONL y el estado de la lectura se preservaron en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
