# Villaseca de la Sagra: fuentes y captura

## Fuentes oficiales consultadas

- [Tablón general de la sede electrónica (Gestiona)](https://villasecadelasagra.sedelectronica.es/board/): fuente de captura de todos los avisos expuestos, sin filtros por tema ni fecha. El lector compartido Gestiona conserva título, expediente, procedimiento, categoría y descripción originales, fechas publicadas y enlace al documento.
- [Bandos Municipales](https://villasecadelasagra.sedelectronica.es/board/974e6d5e-f59b-11de-b600-00237da12c6a/): vista municipal dedicada comprobada; la sede devuelve el estado explícito de lista vacía.
- [Ordenanzas Municipales](https://villasecadelasagra.sedelectronica.es/board/97521486-f59b-11de-b600-00237da12c6a/): vista municipal dedicada comprobada; la sede devuelve el estado explícito de lista vacía.
- [Web oficial del Ayuntamiento](https://villasecadelasagra.es/es): enlaza el tablón general y las dos vistas anteriores. Su apartado de transparencia de [Urbanismo](https://villasecadelasagra.sedelectronica.es/transparency/953f8e6a-1305-427c-bad2-c6356e191d85/) se verificó como transparencia, no como un tablón municipal de avisos ni como inventario de proyectos.
- [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/): boletín provincial general útil para consulta. No se incorpora como feed porque no es un tablón o archivo de ediciones municipal dedicado.

La web municipal no presenta un segundo tablón, una hemeroteca de anuncios ni un archivo público municipal. Se comprobó la ruta `https://villasecadelasagra.sedelectronica.es/board/archive/`, que devuelve 404. La portada del tablón general no ofrece un enlace de archivo. El lector Gestiona recoge los anuncios actualmente expuestos y pagina con el mecanismo AJAX de la sede cuando aparece “Mostrar más”. Las vistas dedicadas de bandos y ordenanzas se revisaron además del listado general; ambas estaban vacías en la lectura. No se incluyen licitaciones de una plataforma independiente ni publicaciones dispersas del BOP general.

## Resultado de la captura en vivo

Se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/` el 2026-12-06. Resultado: `status=ok`, 3 registros, 0 clics AJAX, `truncated=false` y `complete=true`. El tablón devolvió tres avisos en su página actual; el botón de paginación no estaba presente. Las listas de bandos y ordenanzas constaban vacías. La captura está preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Los tres registros acreditaban fecha de publicación **2026-12-04** y conservaron los metadatos de origen:

| Título | Categoría | Procedimiento | Expediente |
| --- | --- | --- | --- |
| Borrador acta 03 12 2026 | Órganos de gobierno | Convocatoria de El Pleno | PLN/2026/5 |
| Propuesta técnica Modificacion puntual 05 POM Villaseca de la Sagra_firm | Urbanismo | Planeamiento General | 746/2026 |
| Publicación Tablón: notificación infructuosa bajas padrón por inscripción indebida | Anuncios | Padrón Municipal de Habitantes | 732/2026 |

Los registros se dejan como `pendiente` para clasificación posterior. La página ofrecía título, expediente, procedimiento, categoría, descripción, fecha de publicación y URL de previsualización documental; no mostraba fecha de fin en estas filas. La notificación padronal demuestra que la captura incluye materias no urbanísticas.

## Cobertura de proyectos y licencias

No se encontró un feed municipal fiable que mantenga un inventario de proyectos o instrumentos urbanísticos con registros propios. El anuncio de planeamiento del tablón es una publicación oficial, pero no se toma como feed completo de proyectos. Por ello `proyectos.enabled=false`. No se verificó un registro público de licencias concedidas (`licencias.enabled=false`). El horario queda desactivado y no se aplica jitter a coordenadas ausentes.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villaseca_de_la_sagra` pasó (2 pruebas): retención de un anuncio de empleo con metadatos originales y lectura de páginas múltiples con categorías mezcladas.
