# Santa Cruz de Bezana: fuentes y cobertura

## Tablón municipal

- Fuente oficial consultada: [Tablón de anuncios de la sede electrónica](https://aytobezana.sedelectronica.es/board/).
- La web municipal enlaza su botón «Tablón de Anuncios» directamente a esa sede: [aytobezana.com](https://aytobezana.com/).
- La regulación municipal identifica el tablón de edictos electrónico integrado en la sede como medio oficial para anuncios y edictos del Ayuntamiento, organismos vinculados y publicaciones que deban insertarse allí. La [referencia publicada en el BOC](https://boc.cantabria.es/boces/verPdfAction.do?idBlob=39103&tipoPdf=0#page=16) es la modificación del reglamento municipal de administración electrónica.
- Plataforma: Gestiona (`aytobezana.sedelectronica.es`). Se usa el lector común `municipio.gestiona_board.read_board`; el manifest activa `anuncios.enabled` y fija el URL oficial.
- El tablón carga 10 avisos inicialmente y ofrece «Mostrar más». No se encontró un enlace o pestaña de archivo separado en el tablón ni en la web municipal; las páginas sucesivas del listado visible se recorren hasta que el propio tablón oculta el botón. El listado observado incluía avisos hasta 2024.

## Captura en vivo

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en el directorio de evidencia:

- Resultado: `status=ok`, `rows=23`, `clicks=2`, `truncated=false`, estado `complete=true`.
- Páginas leídas: URL inicial `https://aytobezana.sedelectronica.es/board/` (10 avisos) y dos respuestas de paginación «Mostrar más» (10 y 3 avisos); 23 identificadores únicos.
- La fuente acredita título, URL de documento, expediente, categoría original, procedimiento original, descripción y fecha de publicación en los 23 registros.
- Fechas de publicación capturadas: `2024-12-18` a `2026-11-30` (23/23). No se expuso fecha de fin en las filas del tablón (0/23).
- Categorías originales: Anuncios 10, Empleo Público 7, Ayudas y Subvenciones 4, Bandos 2. Procedimientos originales conservados: Concesión de Subvenciones 6, Selecciones de Personal y Provisiones de Puestos 7, Disposiciones Normativas 3, Planeamiento de Desarrollo 1, Aprobación o Modificación de Ordenanza Fiscal Reguladora 3, Procedimiento Genérico 2 y Contrataciones. 1.
- La captura incluye avisos no urbanísticos sin filtrar, por ejemplo «Edicto aprobacion Bases emprende 2026» (categoría Ayudas y Subvenciones; procedimiento Concesión de Subvenciones; `2026-11-30`), además de empleo, bandos y otros anuncios.
- Aviso urbanístico conservado en el mismo listado general: «APERTURA INFORMACIÓN PÚBLICA APROb inicial ED UE 2 Y PROYECTO», expediente `2164/2025`, categoría Anuncios, procedimiento Planeamiento de Desarrollo, descripción «Aprobación inicial Estudio de Detalle de la UE-2», publicado `2026-11-05`.
- El URL de cada registro es el enlace oficial `preview-document` del documento publicado. Las filas del tablón no ofrecen un campo separado de adjuntos ni enlaces de fecha de fin; esos campos no se inventan.
- Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Captura generada el `2026-12-06T23:48:28Z` (hora UTC registrada por el runner; 7 de diciembre en hora local).

## Fuentes relacionadas y límites de alcance

- La [sede enlaza su trámite de Urbanismo](https://aytobezana.sedelectronica.es/citizen-service/77b6f9af-4fd8-4a8f-a6eb-b58532a2f48c), pero es un servicio de trámites, no un inventario estructurado de proyectos o planeamiento.
- La [página municipal de Participación Ciudadana](https://aytobezana.com/servicios-municipales/participacion-ciudadana) explica consultas públicas de reglamentos, ordenanzas e instrumentos de planeamiento; no se verificó allí un feed municipal completo, paginado y estable de proyectos. Por ello `proyectos.enabled=false`. Los avisos urbanísticos publicados en el tablón oficial sí quedan dentro de la captura general anterior.
- El [Boletín Oficial de Cantabria](https://boc.cantabria.es/) publica anuncios municipales, pero es el boletín provincial general, no un espejo o archivo dedicado exclusivamente a Santa Cruz de Bezana. Se excluye del conjunto del tablón; sirve como enlace oficial complementario para publicaciones que legalmente deban aparecer allí.
- La sede enlaza el [Perfil del contratante estatal](https://contrataciondelestado.es/), un servicio de contratación separado; queda fuera del tablón y no se marca como una carencia del tablero municipal.
- No se identificó un espejo municipal dedicado alojado por una diputación ni una gaceta municipal independiente.

## Configuración y validación

- INE: `39073`; provincia: Cantabria; comunidad autónoma: Cantabria.
- Licencias, agenda y geocodificación perturbada para coordenadas ausentes: desactivadas (`licencias.enabled=false`, `schedule.enabled=false`, `geocode.jitter_missing=false`).
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santa_cruz_de_bezana` — 2 pruebas correctas. Incluyen conservación de una categoría no urbanística y recorrido de páginas simuladas por el lector compartido.
