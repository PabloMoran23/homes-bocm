# Arratzua-Ubarrundia: fuentes y captura

## Tablón municipal

La web municipal enlaza la sede electrónica de la Diputación Foral de Álava. En su página principal, la sede identifica el acceso **Tablón Edictos**, que abre el tablón de la entidad `ARRAZUA`:

- [Sede electrónica municipal](https://udalenegoitza.araba.eus/arratzua-ubarrundia/es/)
- [Tablón de Edictos de Arratzua-Ubarrundia](https://udalenegoitza.araba.eus/arratzua-ubarrundia/web/tablonEdictos.do?opcion=0&entidad=ARRAZUA&idioma=1)
- [Web oficial del Ayuntamiento](https://arratzua-ubarrundia.eus/es/)

La lectura pública abre el tablón y envía el formulario de consulta sin tipo, procedencia, descripción ni referencia. Amplía el intervalo de fechas del rango inicial de 90 días a 01/01/1900–31/12/2099 para abarcar las publicaciones archivadas accesibles mediante sus filtros. La respuesta de eXperta contiene un único conjunto renderizado, sin controles de página, continuación o paginador; no hay páginas adicionales que recorrer. Una petición fallida se registra como captura fallida, y un HTML que no corresponda a resultados del tablón no se acepta como una lista vacía.

### Captura en vivo

Lectura realizada el 06/12/2026 mediante `municipio.anuncios_runner.update`, con salida en `evidence/`:

- Páginas/solicitudes consultadas: 1 vista pública del tablón y 1 envío de búsqueda al mismo tablón; un conjunto de resultados, 0 páginas siguientes.
- Avisos: 1; `complete: true`, `truncated: false`.
- Publicación: «SELECCION DE PERSONAL: CONTRATACION DE DOS PEONES PARA TRABAJOS DE JARDINERIA-ALBAÑILERIA DURANTE 3 MESES».
- Metadatos de origen: categoría `Alcaldía`; referencia `1704/2026`; expediente `2026/658`; publicado el 19/11/2026; retirada el 10/12/2026. La sede no expone procedimiento ni descripción separada del título.
- Adjuntos públicos: «Publicación» y «BANDO PEONES 2026», ambos enlazados desde la consulta por su identificador de documento.
- Consulta histórica de comprobación (01/01/2010–06/12/2026): devolvió el mismo aviso. El intervalo 2020 no devolvió avisos. El tablón permite buscar por fecha, pero no se encontró un archivo histórico distinto ni publicaciones anteriores en la búsqueda ampliada.
- Evidencia conservada: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

No se filtran categorías: la prueba de captura incluye una convocatoria de empleo, aunque no sea urbanismo. `procedimiento` queda vacío porque la sede no lo proporciona como campo distinto. La clasificación editorial queda `pendiente` para el pipeline compartido.

## Otras páginas y límites del alcance

- La web municipal expone [Noticias](https://arratzua-ubarrundia.eus/es/noticias), un publicador general de noticias y agenda (la página examinada mostraba 814 resultados y paginación). No se presenta como tablón de edictos ni boletín; no se mezcla su feed general con los avisos formales del tablón.
- La sede enlaza el [Perfil del contratante](https://arratzua-ubarrundia.eus/es/ayuntamiento/perfil-contratante), servicio de contratación separado. No forma parte de la captura del tablón. El [BOTHA](https://www.araba.eus/botha/) es el boletín general de Álava, no un archivo municipal dedicado; no se incorpora como feed.
- Las áreas municipales [Empleo público](https://arratzua-ubarrundia.eus/es/ayuntamiento/empleo-publico) y [Subvenciones](https://arratzua-ubarrundia.eus/es/ayuntamiento/subvenciones) son páginas temáticas de consulta, no otros tablones oficiales. Los avisos que se exponen en el tablón quedan cubiertos sin filtrar por materia.

## Planeamiento y proyectos

La página municipal de [Normativa urbanística](https://arratzua-ubarrundia.eus/es/ayuntamiento/normativa-municipal/normativa-urbanistica) enlaza explícitamente «Plan General de Ordenación Urbana (PGOU) y sus modificaciones» al [índice oficial de planeamiento de Álava](https://web.araba.eus/es/urbanismo/planeamiento-urbanistico). Se conserva una salida normal de proyecto para ese feed oficial; no se infieren fechas, fase ni geometría y `publication_ready` queda en `false`. No se verificó un registro público de licencias concedidas, por lo que licencias están desactivadas.
