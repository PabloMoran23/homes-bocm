# Jamilena: captura municipal

Revisión de fuentes y captura en vivo: 2026-12-05. Las publicaciones se capturan sin filtrar por tema, categoría ni antigüedad.

## Fuentes oficiales comprobadas

- **Tablón municipal principal (Gestiona):** <https://jamilena.sedelectronica.es/board/>. Acceso público HTTP 200. Es el tablón configurado en el manifest y lo lee el lector compartido `municipio.gestiona_board`; el portal ofrece títulos, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa del documento.
- **Inicio de la sede:** <https://jamilena.sedelectronica.es/info.0>. La página muestra enlaces recientes del tablón y repite documentos presentes en el listado completo; no es un segundo archivo. Se comprobó que la portada municipal enlaza “Tablón de Edictos” directamente a la sede.
- **Web municipal:** <https://www.jamilena.es/>. Su enlace de Tablón de Edictos apunta a la sede anterior. “Perfil del Contratante” conduce a Contratación del Estado, servicio separado que no forma parte del tablón municipal.
- **Transparencia:** <https://jamilena.sedelectronica.es/transparency>. Expone documentos por categorías de transparencia, no un listado de publicaciones oficiales ni un archivo del tablón; no se añadió como feed de anuncios.
- **Diputación de Jaén:** <https://sede.dipujaen.es/Tablon>. Se comprobó el tablón provincial. Sus tipos visibles corresponden a Diputación, IEG y SPGTR; no se encontró un tablón municipal dedicado a Jamilena. No se agrega como feed municipal.
- **BOP de Jaén:** <https://bop.dipujaen.es/>. Es el boletín general provincial y queda fuera de esta captura. Es una fuente útil para consultar edictos publicados en el BOP, pero no sustituye al tablón municipal.

No se encontró en la sede una opción pública de archivo histórico del tablón ni una lista municipal adicional. La página actual accesible representa las publicaciones expuestas en el tablón. Por ello, la completitud declarada es la del listado público actual, no un histórico de publicaciones retiradas.

## Captura

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. El lector recibió HTTP 200, visitó la página del tablón (1 página, 0 clics «Mostrar más») y obtuvo **12 anuncios**, sin truncamiento. La página no presentó botón de paginación ni un archivo público.

- Estado: `evidence/anuncios_state.json` (`complete: true`, `rows: 12`).
- Captura normalizada: `evidence/anuncios.jsonl`.
- Evidencia HTML fuente: `evidence/board.html`.
- Categorías tal como las publica el tablón: Anuncios (7), Ayudas y Subvenciones (5).
- Fechas de publicación expresas: 12/12; intervalo documentado 2025-01-15 a 2026-11-30. No se inventaron fechas de fin.
- Los 12 registros incluyen título, enlace HTTP(S) de vista previa, expediente, procedimiento, categoría y descripción. Los enlaces de descarga/adjuntos, cuando existan dentro del documento de vista previa, no se publican como una columna separada del listado.
- El lector comparte un ID estable basado en host Gestiona e identidad del documento. La clasificación posterior asignó clases informativas, pero no filtra publicaciones.

## Cobertura de proyectos

Se revisaron la web municipal, el catálogo público de la sede y su portal de transparencia. No se identificó un feed oficial municipal verificable de planeamiento o proyectos con inventario de actuaciones; los documentos sueltos publicados en el tablón no constituyen tal inventario. Por eso `proyectos.enabled: false`. `licencias.enabled: false` y `schedule.enabled: false`; `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_jamilena` pasa 2 pruebas. Una valida el manifest y la otra simula dos páginas Gestiona, incluyendo un aviso a proveedores (no urbanístico), para comprobar la paginación del lector compartido.
