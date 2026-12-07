# Zújar: fuentes municipales

Revisión y captura en vivo: 2026-12-06. Código INE 18194; provincia Granada; comunidad autónoma Andalucía.

## Tablón oficial

Fuente capturada: [Tablón de anuncios de la Sede Electrónica de Zújar](https://zujar.sedelectronica.es/board/). La sede usa Gestiona; el manifest activa `anuncios.enabled: true` y fija esta URL oficial para que `municipio.gestiona_board` recorra el tablón completo. La portada [Inicio de la sede](https://zujar.sedelectronica.es/) y su página [Tablón de anuncios](https://zujar.sedelectronica.es/info.0) enlazan al mismo servicio. Se revisó también la web municipal, que deriva los trámites, normativas y perfil del contratante a esta sede: [Trámites municipales](https://aytozujar.es/tramites/).

Captura pública y de solo lectura ejecutada mediante `municipio.anuncios_runner.update`, con `_output_dir` en `evidence/`. El lector visitó la página inicial y realizó tres peticiones «Más publicaciones»; terminó al desaparecer la opción de cargar más. Resultado: 67 anuncios únicos, 3 cargas adicionales, `truncated=false` y `complete=true`. Los 67 tienen ID estable, título, URL de vista previa del documento, expediente, procedimiento, categoría, descripción y fecha explícita. No se observó fecha de fin en los registros. Fechas de publicación observadas: 2011-06-20 a 2026-12-03, en 12 fechas distintas. Procedimientos originales: Otros 45, Procedimiento Genérico 19, Licencias Urbanísticas 2 y Disposiciones Normativas 1. Categorías originales: Urbanismo 42, Anuncios 18, Bandos 3, Ordenanzas y reglamentos 3 y Órganos de gobierno 1. Los 67 quedan `pendiente` de clasificación posterior.

La muestra incluye avisos no urbanísticos (por ejemplo, empleo y normativa), y se conservaron todos sin filtro temático. La sede devuelve enlaces `preview-document` en el listado; no se transformaron en enlaces a adjuntos individuales ni se inventó información que no ofrece la fila. El tablero contiene además documentos urbanísticos municipales antiguos (fechados en 2011), que también se conservaron. La captura original de cada respuesta HTML y el resultado JSONL/estado se preservan en `evidence/zujar_board_page_01.html` a `zujar_board_page_04.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

No se encontró un segundo tablón municipal o una réplica oficial dedicada alojada por la Diputación. El [BOP de Granada](https://bop.dipgra.es/) es el boletín provincial general, no una réplica exclusiva del tablón de Zújar; queda fuera de esta captura. El [perfil de contratante](https://contrataciondelestado.es/) es un servicio independiente; sus anuncios publicados también en el tablón municipal sí están capturados allí.

## Planeamiento y proyectos

Se revisó la categoría municipal [Urbanismo](https://aytozujar.es/category/urbanismo/) y las publicaciones sobre el [proceso de consulta del PBOM](https://aytozujar.es/consulta-publica-del-nuevo-plan-basico-de-ordenacion-municipal-pbom-de-zujar/), la [presentación del PBOM](https://aytozujar.es/un-paso-adelante-para-zujar/) y la [iniciativa del PGOU](https://aytozujar.es/iniciativa-del-plan-general-de-ordenacion-urbana-de-zujar/). Son noticias y avisos puntuales, no un registro completo y estructurado de expedientes de planeamiento con estado y documentos fuente. Por ello `proyectos.enabled=false`; la cobertura de anuncios del tablón sigue activa e incluye las publicaciones urbanísticas que aparecen en él. No se extrajeron noticias como si fueran un inventario oficial de proyectos.

`licencias.enabled=false`: no se verificó un registro público completo de licencias. `schedule.enabled=false`: no se verificó un calendario oficial de publicaciones municipales que deba capturarse. `geocode.jitter_missing=false`.

## Evidencia y validación

- URL del feed capturado: https://zujar.sedelectronica.es/board/
- Páginas recorridas: primera página del tablón y tres respuestas sucesivas de «Más publicaciones» (4 respuestas en total).
- Captura: 67 filas; completa, sin límite ni fallos de página.
- Prueba determinista: `python -m unittest municipio.test_zujar` (incluye avisos de empleo y ordenanza y verifica la paginación de varias páginas).
