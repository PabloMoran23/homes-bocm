# Investigación de fuentes municipales — Carrión de los Condes

## Cobertura de anuncios

Fuente primaria: [Tablón de anuncios de la sede electrónica municipal](https://carriondeloscondes.sedelectronica.es/board/). El [Portal de Transparencia municipal](https://www.carriondeloscondes.org/ayuntamiento/portal-de-transparencia/) enlaza expresamente a este tablón. Está servido por Gestiona y muestra el listado público “Todos”, incluidos categoría, procedimiento, expediente, descripción y fecha de publicación. Se usa el lector compartido `municipio.gestiona_board.read_board`; no se aplican filtros de tema, categoría ni fecha. El listado sirve una colección activa y el acceso público probado no ofrece un índice histórico separado ni una opción visible de archivo. No se añade el BOP de Palencia general ni la plataforma independiente de contratación.

También se revisó la sección municipal de [Urbanismo](https://www.carriondeloscondes.org/ayuntamiento/urbanismo/). No ofrece un registro fiable y completo de publicaciones o expedientes de planeamiento; por eso `proyectos.enabled` permanece en `false`. Las menciones a planeamiento publicadas en el tablón sí se capturan como anuncios ordinarios. Licencias y agenda se mantienen desactivadas.

## Captura y evidencia

Captura pública ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir` dirigido a `evidence/`:

- Tablón consultado: `https://carriondeloscondes.sedelectronica.es/board/`.
- Páginas HTTP visitadas: 1 (listado inicial); el sitio no ofreció control “Más publicaciones”/paginador en esta respuesta. Clics de paginación: 0. No se observó fallo ni límite; `truncated=false`.
- Registros únicos: 9, todos con ID `gestiona-…` estable basado en sede y UUID del documento. Captura completa según el estado del lector.
- Fechas de publicación expresas: 9/9; intervalo observado: 2026-03-11 a 2026-11-26. No se atribuyeron fechas no presentes en el listado.
- Metadatos de fuente conservados cuando estaban disponibles: título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha. No había fecha de fin en las filas observadas. Las categorías y procedimientos originales se mantienen; la clase queda `pendiente` para clasificación posterior.
- Muestras comprobadas: avisos de ayudas/subvenciones y concursos, padrón municipal y convocatorias de actividades. La lectura no restringe el tipo de aviso.
- Evidencia preservada: `evidence/board-initial.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Otras páginas revisadas: portal de transparencia (identifica el tablón y lo enlaza) y página municipal de Urbanismo (sin feed completo verificable). La web municipal y su sección de noticias no se tratan como tablones oficiales adicionales: no presentan un índice oficial de edictos complementario. La ausencia de una opción de archivo visible limita la captura a los anuncios expuestos por el tablón actual; el portal no ofreció una colección histórica pública durante esta revisión.
