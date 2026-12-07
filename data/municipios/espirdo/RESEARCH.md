# Espirdo: fuentes y cobertura

Revisión de fuentes públicas: 2026-12-06. La captura de anuncios se ejecutó
localmente ese día mediante `municipio.anuncios_runner.update` con el directorio
de salida configurado en `evidence/`.

## Tablón municipal

- Tablón electrónico oficial Gestiona: <https://espirdo.sedelectronica.es/board/>.
- Página de inicio oficial de la sede, que muestra el mismo tablón y enlaza
  «Más publicaciones»: <https://espirdo.sedelectronica.es/info.0>.
- La sede también enlaza el <https://espirdo.sedelectronica.es/transparency>
  Portal de transparencia.
- No se encontró una URL de archivo independiente en el tablón ni una réplica
  municipal dedicada de anuncios en la Diputación. La página `/board/` y el
  módulo de tablón de `/info.0` son el mismo origen, no feeds distintos.
- La autoridad usa Gestiona (`espublico gestiona` en los metadatos de la sede),
  por lo que `anuncios.enabled: true` y `anuncios.board_url` apuntan al lector
  compartido `municipio.gestiona_board`; no se implementa un lector duplicado.

### Captura verificada

El lector en vivo consultó una página del tablón, hizo 0 peticiones «Mostrar
más» y obtuvo 3 avisos. Devolvió `truncated: false`; la captura está completa
para la lista que la sede expuso en esa lectura. Los registros, el estado del
tablón y los enlaces oficiales a documentos se guardaron en
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría publicada |
| --- | --- | --- | --- | --- |
| 2026-12-03 | Anuncio de la convocatoria | PLN/2026/5 | Convocatoria de El Pleno | Anuncios |
| 2026-11-18 | Propuesta Espirdo | 990/2026 | Cesiones de Bienes | Anuncios |
| 2026-11-05 | 2.- BANDO periodo para sacrificar cerdos, jabalís para autoconsumo etc | 948/2026 | Servicios Públicos | Bandos |

El tercer registro es un aviso no urbanístico. Los tres incluyen descripción,
fecha de publicación y enlace `preview-document` en la sede. El tablón no
publicó fecha de fin ni enlaces de adjuntos separados en las columnas capturadas.
Los datos originales de procedimiento y categoría se conservan; el pipeline
marca los tres como `pendiente` para clasificación posterior.

El lector compartido recorre la paginación Wicket «Mostrar más» cuando está
presente. La lectura en vivo de Espirdo tenía una sola página, de modo que no
hubo una segunda página real que visitar. `municipio.test_espirdo` verifica de
forma determinista el flujo de dos páginas, la deduplicación por identidad y
la conservación de un aviso de categoría `Bandos`.

## Planeamiento, licencias y otras fuentes

- La sede expone un Portal de transparencia con una categoría denominada
  «7. URBANISMO, OBRAS PÚBLICAS Y MEDIO AMBIENTE» (37 elementos al revisar la
  página). Es un archivo documental de transparencia con categorías generales,
  no se verificó como un registro exhaustivo de anuncios o un feed actual de
  proyectos de planeamiento. Un elemento mostrado en la página era un
  documento de formalización de contrato; el resto exige navegación de la
  interfaz Wicket. Por eso `proyectos.enabled: false` y no se presenta esa
  categoría como feed de proyectos.
- No se verificó un registro público y completo de licencias, por lo que
  `licencias.enabled: false`.
- No se identificó un calendario oficial de ejecuciones de obra/programación;
  `schedule.enabled: false`.
- El sitio web municipal enlazado desde la sede (`https://www.espirdo.es/`)
  respondió HTTP 403 en la revisión. La sede electrónica oficial sí respondió
  públicamente y se usó como alternativa para el tablón y la transparencia.
- Se revisó la existencia de documentos municipales en canales externos, pero
  no se encontró un boletín o espejo dedicado que justifique sumar el BOP
  provincial general. El BOP general y el perfil/plataforma de contratación
  independiente no forman parte de esta captura municipal del tablón.

## Configuración geográfica

INE `40077`; provincia Segovia; comunidad autónoma Castilla y León.
`geocode.jitter_missing` permanece en `false`; no se infieren coordenadas.
