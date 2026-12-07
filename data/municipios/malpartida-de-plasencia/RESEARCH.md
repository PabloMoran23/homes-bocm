# Investigación de fuentes: Malpartida de Plasencia

## Tablón oficial y captura

- Sede electrónica municipal: <https://malpartidadeplasencia.sedelectronica.es/>.
- La portada (`/`) y la página de información (`/info.0`) enlazan al tablón. `/info.0` es una vista resumida de tres avisos; no se suma como una fuente distinta.
- Lista oficial completa expuesta: <https://malpartidadeplasencia.sedelectronica.es/board/>. Es un tablón Gestiona. Se configuró `anuncios.enabled: true` y esa URL oficial como `anuncios.board_url`; el paso de captura usa `municipio.gestiona_board.read_board`.
- Se consultó una vista de documento desde la lista: <https://malpartidadeplasencia.sedelectronica.es/preview-document/e7093564-decb-469a-96fa-d1be5c963850>. El tablón ya expone URL individual de vista previa por aviso. Esa página ofrece «Descargar una copia» con un enlace de sesión opaco; la lista no expone enlaces permanentes de adjunto aparte de las vistas previas.
- La lista directa devolvió 15 filas en la primera respuesta y no incluyó control «Mostrar más» ni paginador. El lector hizo 0 clics AJAX, encontró 15 IDs únicos y devolvió `truncated: false`; la lectura se considera completa respecto a la lista oficial expuesta. No se encontró un archivo histórico público separado en las páginas municipales inspeccionadas. No se infieren avisos históricos que no estén actualmente listados.
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 15 avisos, todos `clase: pendiente`. El estado indica `complete: true`, `clicks: 0`. Hay 15 títulos, 15 descripciones, 15 expedientes, 15 categorías, 15 procedimientos, 15 URLs de vista previa y 15 fechas de publicación explícitas; no hay fechas de fin indicadas.
- Categorías originales: Empleo Público (6), Ordenanzas y reglamentos (4), Ayudas y Subvenciones (3), Anuncios (1), Órganos de gobierno (1). Procedimientos: Otros (9), Procedimiento Genérico (4), Selecciones de Personal y Provisiones de Puestos (1), Expediente Libre (1). Fechas explícitas: 2010-11-16 (3), 2011-05-05 (1), 2011-06-15 (1), 2012-04-16 (1), 2012-06-06 (1), 2012-07-10 (1), 2012-07-13 (1), 2012-09-25 (1), 2025-09-17 (1), 2026-09-24 (3), 2026-10-28 (1).
- No se añadió el BOP provincial general ni el tablón general de la Diputación de Cáceres como feeds del municipio. Son servicios provinciales generales, no espejos dedicados del tablón municipal. El tablón capturado sí incluye los avisos municipales que la sede publica, sin filtrar por materia.

## Planeamiento / proyectos

- El registro oficial SITEX de la Junta de Extremadura tiene una ficha vigente del Plan General Municipal: <https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/37280>.
- La ficha acredita estado vigente, referencia PGM, depósito CC/056/2022, aprobación definitiva 2022-09-29, depósito 2022-11-25 y publicación definitiva en DOE 2022-12-01. Enlaza tres documentos del plan: <https://sitex.juntaex.es/SITEX/ptofiguras/downloaddocumento/14344>, <https://sitex.juntaex.es/SITEX/ptofiguras/downloaddocumento/14346> y <https://sitex.juntaex.es/SITEX/ptofiguras/downloaddocumento/14345>. También enlaza las publicaciones oficiales del DOE: <https://doe.juntaex.es/pdfs/doe/2022/2310o/22AC0088.pdf> y <https://doe.juntaex.es/pdfs/doe/2023/1110o/23AC0027.pdf>.
- `proyectos.enabled: true` conserva esta fuente de planeamiento oficial en la salida normal. La cobertura de proyectos representa el instrumento registrado (PGM) y sus documentos; no pretende ser una relación de todos los expedientes urbanísticos municipales ni incluye geometría, al no estar vinculada una geometría verificable a esta captura.
- Licencias y calendario quedan desactivados: no se verificó un registro público y fiable de licencias ni una fuente municipal de calendario. No se inventan coordenadas; `geocode.jitter_missing` permanece en `false`.

## Validación reproducible

- Pruebas ejecutadas con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_malpartida_de_plasencia`: 4 tests aprobados. Incluyen una publicación de Empleo Público no urbanística, un escenario de dos páginas en el lector compartido y el parser del PGM.
- Captura real ejecutada con `municipio.anuncios_runner.update` usando `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 15 filas, 0 clics, `truncated=false`.
