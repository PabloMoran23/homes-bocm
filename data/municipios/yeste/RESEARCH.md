# Yeste: fuentes municipales

Consulta en directo: 2026-12-06. La captura se ejecutó en lectura pública anónima, sin iniciar sesión ni enviar formularios de alta. Los formularios POST usados fueron los del paginador público de Sedipualba.

## Anuncios

Fuentes incluidas en la unión deduplicada:

| Fuente | Listados y páginas consultados | Registros fuente | Resultado |
|---|---|---:|---:|
| [Tablón electrónico Sedipualba](https://yeste.sedipualba.es/tablondeanuncios/) | Listado vigente: 1 página. [Histórico de anuncios retirados](https://yeste.sedipualba.es/tablondeanuncios/default.aspx?pub=false): 29 páginas (las 28 primeras con 30 filas y la última con 29). Se abrió el detalle público de cada fila. | 21 vigentes + 869 históricos; 1 coincidencia entre ambos listados. | 889 avisos únicos de la sede. |
| [Archivo municipal, categoría Anuncio](https://yeste.es/category/anuncio/) | 2 páginas de archivo; 16 entradas y 16 páginas de detalle. La página 2 es la última accesible. | 16 | 12 entradas nuevas; 4 coincidían con avisos de la sede por título y fecha. Sus URL y categoría se conservan en los registros deduplicados. |

La captura final contiene **901 avisos únicos** y **938 solicitudes HTTP** entre listados, paginación y páginas de detalle. `anuncios_state.json` marca `complete: true` (`truncated: false`). La selección «Todos los años» del histórico muestra 29 páginas y cubre fechas de 2018-05-11 a 2026-12-03. La página ofrece opciones de año de 2011 a 2026; al probar la selección pública de años, el servidor mantuvo el mismo primer listado de 2026, sin exponer una página adicional ni un conjunto anterior verificable.

Metadatos observados en la unión final:

- Fecha de publicación: 901/901; rango 2018-05-11 a 2026-12-03. En la sede se toma de la fecha expuesta/sello o del rango fechado del listado; en el archivo WordPress, de su fecha `time` publicada.
- Fecha de fin: 886/901, solo cuando figura en la sede.
- Categoría original: 16/901 entradas del archivo municipal conservan la categoría `Anuncio`; la sede no muestra una categoría individual en las fichas consultadas. Procedimiento y expediente no se exponen en las páginas públicas examinadas.
- Descripción: 901/901; se conserva el texto de la ficha o entrada. Hay adjuntos enlazados en 898 registros; las URL públicas se mantienen en `adjuntos`.

No se filtró por tema, título ni fecha. Las cuatro coincidencias entre la web municipal y la sede conservan las URL de ambas fuentes y la categoría del archivo en los campos de fuentes adicionales. Las páginas HTML de listados y detalles, más RSS y páginas de planeamiento, se preservan en `evidence/source_pages/`; la salida JSONL completa está en `evidence/anuncios.jsonl` y su estado en `evidence/anuncios_state.json`.

El [BOP general de Albacete](https://www.dipualba.es/bop/) y la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) son enlaces útiles para búsquedas externas, pero no son un tablón municipal ni un archivo dedicado de Yeste y no se mezclan en esta captura. El sitio municipal también enlaza [Normativa Municipal](https://yeste.es/normativa-municipal/), una colección de ordenanzas vigentes, no un listado de avisos.

## Planeamiento y proyectos

Se verificó el registro público oficial de [Programas de Actuación Urbanizadora (PAU) de Albacete](https://urbanismo.castillalamancha.es/registros/pau-ab), servido por la Junta de Comunidades de Castilla-La Mancha. El registro incluye **PAU “EL PINICO”**, de Yeste, con fecha de aprobación **2020-01-28**. La [ficha oficial](https://urbanismo.castillalamancha.es/registros/pau/pau-el-pinico) indica inscripción, uso residencial y superficie publicada, pero no publica geometría. El adaptador deja la geometría vacía y marca `publication_ready: false`.

Por este feed verificado, `proyectos.enabled` permanece en `true` y se escribe un registro en `evidence/proyectos.jsonl`. Su cobertura es el registro PAU disponible, no un inventario completo del planeamiento vigente, sus modificaciones o todas las obras municipales. No se halló un feed fiable de licencias; `licencias.enabled` queda en `false`. `schedule.enabled` y `geocode.jitter_missing` también quedan en `false`.

## Límites observados

El tablón y todos los 29 selectores de página del archivo retirado respondieron correctamente en la captura. No hubo páginas fallidas ni límite alcanzado. El archivo web municipal solo ofreció dos páginas. La sede no publica categoría/procedimiento individual para sus anuncios. El feed PAU no aporta geometría ni pretende ser el catálogo completo de planeamiento. No se incorporan el BOP provincial general ni el servicio independiente de contratación, conforme al alcance municipal solicitado.
