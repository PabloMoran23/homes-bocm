# Alfoz de Lloredo: fuentes y captura

## Fuentes oficiales revisadas

- **Tablón electrónico municipal (Gestiona):** <https://alfozdelloredo.sedelectronica.es/board/>. La sede enlaza el tablón desde <https://alfozdelloredo.sedelectronica.es/info.0>. La página informativa `info.0` respondió con una redirección 302 circular en la comprobación directa; se comprobó como alternativa oficial el URL exacto del tablón, accesible sin autenticación y con categorías y procedimientos originales. El adaptador usa `municipio.gestiona_board`, que lee todas las filas visibles y sigue la paginación «Mostrar más» de Wicket cuando existe. La incidencia afecta a la página informativa de la sede, no al tablón capturado.
- **Web municipal, etiqueta editorial «Anuncios»:** <https://alfozdelloredo.es/component/tags/tag/anuncios>. En la consulta presentaba tres artículos («A subasta las parcelas urbanas de Rudagüera», comunicado del alcalde e inspección de vehículos). Es un archivo editorial de noticias, no un tablón de exposición pública ni un espejo del tablón electrónico; no se mezcla en la captura jurídica para evitar tratar noticias generales como edictos. Enlaces útiles: <https://alfozdelloredo.es/noticias> y <https://alfozdelloredo.es/>.
- **Boletín Oficial de Cantabria:** <https://boc.cantabria.es/boces/>. Es un boletín general de ámbito autonómico, no un archivo dedicado a Alfoz de Lloredo, por lo que queda fuera de esta captura. Se han visto publicaciones municipales allí, incluidos anuncios de planeamiento; la sede municipal también enlaza el anuncio expuesto cuando corresponde. No hay un espejo municipal dedicado en el BOC que justifique rastrear el boletín general.
- **Planeamiento:** la sede alude a documentos en su Portal de Transparencia, carpeta 7.1 Planeamiento Urbanístico; Cantabria ofrece AUCAN, <https://www.territoriodecantabria.es/urbanismo/aucan> (acceso a su <https://aplicacionesweb.cantabria.es/aucan/public/home>). AUCAN se describe como un archivo informático de documentación municipal y supramunicipal y advierte que su contenido es informativo, sin efectos jurídicos vinculantes; no es un feed de expedientes activos. Se verificó el enlace, el selector de municipios y el acceso al archivo, pero no se identificó un feed fiable de proyectos activos e incrementales. Por ello `proyectos.enabled: false`; la consulta pública de una modificación puntual que figura en el tablón sí se conserva como anuncio. No se inventan geometrías.

## Captura en vivo

Ejecución el 2026-12-06 mediante `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, llamando `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`.

- URL consultada: <https://alfozdelloredo.sedelectronica.es/board/>.
- Páginas: 1 página inicial; 0 peticiones «Mostrar más»; no había enlace de continuación. `complete: true`, `truncated: false`.
- Resultado: 9 avisos, todos `clase: pendiente`, sin filtros. Categorías originales: Anuncios (5), Bandos (4). Procedimientos: Planeamiento General, Concesión de Subvenciones, Servicios Públicos, Calendario Fiscal, Campañas de Imagen y Promoción, Calidad Ambiental, Acceso a la Información Pública, Convenio con Solidaridad Intergeneracional para realización de una actuación de formación gratuitas y TABLON DE ANUNCIOS (uno de cada uno).
- La fuente acredita expediente, título, descripción, categoría, procedimiento, fecha de publicación y enlace `preview-document` en los 9 registros. No expone fecha de fin en las filas. El rango de fechas explícitas de publicación es 2015-09-25 a 2026-10-19. El identificador estable se deriva del host de sede y el ID del documento Gestiona. Se conserva el enlace público de vista previa del documento como URL del aviso.
- Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/board_page_1.html`.

## Cobertura y límites

La captura cubre el tablón electrónico oficial y su paginación pública; la lectura comprobada fue completa. No se encontró un archivo histórico independiente del tablón. El archivo «Anuncios» de la web municipal es editorial y no un tablón formal; se documenta como enlace útil, pero queda fuera del universo de edictos. El BOC general y los portales de contratación independientes no se presentan como feeds municipales omitidos. No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). No hay un feed fiable de proyectos municipales activos (`proyectos.enabled: false`). Sin horario publicado ni coordenadas verificadas; `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Verificación local

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alfoz_de_lloredo` — 2 pruebas correctas. Cubren la conservación de un bando no urbanístico con categoría/procedimiento/fecha y el avance por una página adicional simulada del lector compartido.
