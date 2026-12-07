# Belvís de la Jara: fuentes y cobertura

## Captura de anuncios

- **Tablón oficial:** [https://belvisdelajara.sedelectronica.es/board/](https://belvisdelajara.sedelectronica.es/board/), sede municipal esPublico Gestiona. Se utiliza `municipio.gestiona_board.read_board` mediante `anuncios.enabled: true`; no hay filtros por tema, categoría o fecha.
- **Página de inicio de la sede:** [https://belvisdelajara.sedelectronica.es/info.0](https://belvisdelajara.sedelectronica.es/info.0), enlaza el tablón y enseña los avisos recientes.
- **Web municipal:** [https://www.belvisdelajara.org/](https://www.belvisdelajara.org/) contiene el enlace «Tablón Anuncios» a [https://www.belvisdelajara.org/tablon-de-anuncios/](https://www.belvisdelajara.org/tablon-de-anuncios/). Ese destino respondió HTTP 404 durante la revisión. El tablón oficial accesible de la sede es la alternativa verificada.
- **Canal municipal complementario:** [https://www.bandomovil.com/belvis](https://www.bandomovil.com/belvis), «Belvís de la Jara Informa», está integrado en la web municipal mediante iframe. Es un flujo de comunicación local («Info General») con noticias y carteles, no un tablón de edictos ni una gazeta municipal estructurada. Se deja como enlace útil y no se mezcla con la captura del tablón. Incluye una copia del decreto sobre la barra del Salón Cultural, también publicado en la sede.

## Ejecución verificada

Captura pública de solo lectura el **2026-12-06** desde `municipio.anuncios_runner.update`, con `manifest._output_dir` en `evidence/`:

- Resultado: `status=ok`, **9 avisos**, **0** clics de paginación, `truncated=false`, estado `complete=true`.
- La página del tablón presentó los nueve registros y no mostró control «Mostrar más» ni enlace de archivo. No se encontró un archivo público separado del tablón. La lectura completa refleja lo que la sede expone actualmente; no equivale a un histórico de avisos retirados.
- Fechas de publicación expresas observadas: del **2025-01-10** al **2026-11-23**. Todos los nueve registros tenían fecha, categoría/procedimiento, expediente, descripción y enlace de documento; el tablón no mostró fecha de fin. Los enlaces de documento son `https://belvisdelajara.sedelectronica.es/preview-document/<UUID>`.
- Categorías originales: «Anuncios» (6), «Ayudas y Subvenciones» (1), «Órganos de gobierno» (1) y «Bandos» (1). Procedimientos: «Contrataciones» (2), «Subvenciones Solicitadas a Otra Administración» (1), «Convocatoria de El Pleno» (1) y «Gestión de Archivo y Documentación» (5). Se conserva todo sin selección temática; por ejemplo, la adquisición de maquinaria subvencionada no es urbanismo.
- Evidencia local generada por el runner: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

El portal de transparencia, las licitaciones del Perfil del Contratante y el BOP de Toledo son servicios/listados distintos, no réplicas dedicadas del tablón municipal. No se agregan a esta captura. El sitio municipal enlaza el Perfil del Contratante en la sede, que a su vez dirige a la plataforma estatal; no se consulta como fuente de anuncios.

## Planeamiento, licencias y otras salidas

- La sede expone **Urbanismo y Actividades** en [https://belvisdelajara.sedelectronica.es/citizen-service/acaaca0a-713f-41f4-96dd-437a6306cea9](https://belvisdelajara.sedelectronica.es/citizen-service/acaaca0a-713f-41f4-96dd-437a6306cea9), una categoría de trámites y servicios, no un inventario verificable de instrumentos o proyectos publicados ni un registro de licencias concedidas.
- No se verificó un feed fiable de planeamiento; `proyectos.enabled=false`. Las menciones de actuaciones urbanísticas que aparezcan en el tablón general sí entran en la captura de anuncios sin filtro.
- `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`. No se infieren fechas, planeamiento ni coordenadas.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_belvis_de_la_jara` pasa dos pruebas deterministas: preservación de un aviso de subvención y recorrido de dos páginas simuladas del lector Gestiona.
