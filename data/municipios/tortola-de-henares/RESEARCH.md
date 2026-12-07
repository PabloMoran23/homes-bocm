# Tórtola de Henares: fuentes y cobertura

## Tablón y avisos municipales

- **Tablón oficial:** [https://tortoladehenares.sedelectronica.es/board/](https://tortoladehenares.sedelectronica.es/board/), plataforma Gestiona. Se utiliza `municipio.gestiona_board.read_board` mediante `anuncios.enabled: true`; no requiere lector específico.
- **Página de inicio de la sede:** [https://tortoladehenares.sedelectronica.es/info.0](https://tortoladehenares.sedelectronica.es/info.0). Enlaza el tablón y presenta los tres avisos capturados. El tablón no ofrece un archivo histórico separado ni controles de paginación en la lectura comprobada.
- **Panel “Avisos” municipal:** [https://tortoladehenares.es/](https://tortoladehenares.es/). La página consultada indica «Actualmente, no hay ningún aviso publicado»; no expone un listado o archivo adicional de avisos.
- **BOP de Guadalajara:** [https://boletin.dguadalajara.es/](https://boletin.dguadalajara.es/). Se verificó como boletín provincial general, sin localizar un tablón municipal dedicado ni un archivo de ediciones exclusivo de Tórtola. Según el alcance acordado, ese feed provincial general no forma parte de esta captura. Los enlaces a sus publicaciones pueden servir para consultar referencias citadas por anuncios del Ayuntamiento.
- El menú de la sede también enlaza el perfil de contratante. Es un servicio de contratación separado, no un tablón municipal ni un espejo dedicado, por lo que queda fuera de esta captura. La página municipal de noticias es una hemeroteca general, no un tablón o boletín oficial.

### Captura en vivo

Ejecutado `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`, el 2026-12-06. Resultado: `status=ok`, 3 registros, 0 clics adicionales, `truncated=false` y `complete=true`. Los tres registros quedaron con `clase=pendiente` y conservan la categoría `Anuncios` y los procedimientos originales.

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría | URL oficial del documento |
|---|---|---|---|---|---|
| 2026-11-26 | Acta del Tribunal calificador de 19 de noviembre de 2026 | 525/2025 | Selecciones de Personal y Provisiones de Puestos | Anuncios | https://tortoladehenares.sedelectronica.es/preview-document/9ba8ad16-3133-4ed5-b073-3234a415fe58 |
| 2026-11-09 | Aprobación de la denominación de los viales del Sector 4 (B.O.P. 9 de noviembre de 2026) | 399/2026 | Datos de la Vía Pública | Anuncios | https://tortoladehenares.sedelectronica.es/preview-document/0072c4fd-4a04-4d0e-9e72-bd53efb4318d |
| 2026-10-29 | Acuerdo sobre la alegación interpuesta | 80/2026 | Selecciones de Personal y Provisiones de Puestos | Anuncios | https://tortoladehenares.sedelectronica.es/preview-document/81dabfda-d0f9-4ee6-849e-7ddd01e894c5 |

El registro del acta de selección confirma que la captura incluye avisos no urbanísticos. No se asignaron fechas de fin porque el listado no las proporciona. La evidencia de la lectura está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y proyectos

- **Fuente municipal verificada:** [https://tortoladehenares.es/areas/urbanismo/](https://tortoladehenares.es/areas/urbanismo/), que enlaza el [Plan de Ordenación Municipal](https://tortoladehenares.es/wp-content/uploads/Plan-de-Ordenacion-Municipal-de-Tortola-de-Henares.pdf).
- La página ofrece el documento del plan, pero no fecha de aprobación/publicación, expedientes de modificaciones en curso ni geometría descargable asociada. El adaptador conserva el POM como registro de planeamiento; deja fecha y geometría vacías. No se encontró un inventario municipal adicional de proyectos urbanísticos.
- Por tanto `proyectos.enabled=true` mantiene la salida normal para el instrumento de planeamiento comprobado. No se habilitan licencias porque no se verificó un registro público de licencias concedidas.

## Configuración y límites

INE `19286`, provincia `Guadalajara`, comunidad autónoma `castilla-la-mancha`. `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`. No se reportan como faltantes los anuncios del BOP general ni los registros de la plataforma de contratación separada, ya que están fuera del ámbito municipal de esta captura. No se observó un fallo de fuente ni una limitación de páginas en la lectura en vivo.
