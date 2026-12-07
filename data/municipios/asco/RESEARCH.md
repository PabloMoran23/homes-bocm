# Ascó: fuentes de anuncios y cobertura

Verificación y captura en vivo: 2026-12-06. Acceso anónimo de solo lectura.

## Fuentes oficiales consultadas

- [Página municipal Tauler d'Anuncis](https://www.asco.cat/ajuntament/informacio/tauler-danuncis/): enlaza expresamente el [tablón de la Seu Electrònica](https://asco.eadministracio.cat/board/) y el [e-TAULER de la Generalitat](https://tauler.seu-e.cat/inici?idEns=4301920002). Ambas fuentes son dedicadas a Ascó.
- [Gestiona, tablón municipal](https://asco.eadministracio.cat/board/): el lector compartido (`municipio.gestiona_board.read_board`) obtuvo los 11 registros que exponía en la lista pública, incluidos empleo, edictos y procedimientos genéricos. La respuesta no ofreció un control «Mostrar más» ni una página siguiente. Conserva los títulos, enlaces de documento, expediente, procedimiento, categoría y fechas de publicación que figuraban en cada fila.
- [e-TAULER, entidad Ajuntament d'Ascó](https://tauler.seu-e.cat/inici?idEns=4301920002): la aplicación pública usa la API `https://tauler.seu-e.cat/api/edictes` con filtros de estado y paginación declarada. Se leyeron los estados `1` (vigentes; respuesta completa de cero registros) y `0` (archivo; tres registros, una página). El estado `2` devuelve los mismos registros históricos que el estado `0` y no se vuelve a contar como fuente distinta. Se consultó el detalle público de cada registro para conservar expedientes y enlaces resolutores de documentos. Esta API devolvió las fechas de publicación y retirada, categoría de procedencia, descripción y etiquetas históricas.

## Captura de evidencia

La ejecución requerida de `municipio.anuncios_runner.update` escribió [anuncios.jsonl](../../../evidence/anuncios.jsonl) y [anuncios_state.json](../../../evidence/anuncios_state.json) en el directorio de evidencia del lote. Resultado: `status=ok`, 14 registros, `complete=true`, `truncated=false`; el estado guardado informa `clicks=2` por las dos consultas de listas e-TAULER. Composición: 11 registros Gestiona y 3 registros e-TAULER. Se visitaron tres páginas de lista en total: una respuesta/lista Gestiona y una página de cada lista e-TAULER (vigentes y archivo). Se consultaron los detalles de los tres archivos para sus metadatos y enlaces de adjuntos. El tablón Gestiona no requirió paginación adicional.

Fechas documentadas en la captura:

- Gestiona: 2025-07-03 a 2026-12-04; no se publicaba fecha de fin en las filas consultadas.
- e-TAULER: publicaciones 2023-06-09 y 2023-08-23; retiradas entre 2023-08-10 y 2023-10-16.

El archivo de e-TAULER contiene tres anuncios de información pública sobre los parques solares Ascó I, II y III. Sus etiquetas indican `HISTORIC`; la fuente los mantiene accesibles en el archivo. El listado de vigentes no reportó anuncios. Se conserva la categoría original `Procedència/Externa/Externa`, las descripciones y los números de expediente que la fuente aportó.

## Cobertura y límites

La captura une el tablón de la sede municipal y el archivo del espejo oficial de e-TAULER, sin filtros temáticos, por categoría o fecha. Las dos listas respondieron correctamente y comunicaron sus límites; no se observó fallo, cap ni bucle. La sede Gestiona no expuso una sección de archivo separada ni más páginas en su respuesta, así que los anuncios retirados que no figuren en sus 11 filas visibles no se consideran recuperables desde esa lista. El espejo e-TAULER sí publica su archivo y se recorre completo mediante `totalPages`.

La web municipal también señala la publicación oficial general en el BOPT y un perfil de contratante alojado en la Diputació de Tarragona. El BOPT provincial general y el servicio independiente de contratación no son tablones municipales ni archivos dedicados a Ascó; por alcance no se incorporan. No se informa una carencia del tablón municipal por esos feeds.

## Planeamiento

No se verificó un feed municipal fiable y estructurado de proyectos o expedientes de planeamiento; por eso `proyectos.enabled=false`. La captura de anuncios mantiene los anuncios de urbanismo que las fuentes oficiales exponen, pero no equivale a un inventario de planeamiento. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false` permanecen configurados.
