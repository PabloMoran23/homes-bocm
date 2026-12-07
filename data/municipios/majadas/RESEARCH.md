# Majadas: fuentes y captura

## Anuncios municipales

- Tablón oficial Gestiona: <https://majadas.sedelectronica.es/board/>. Se usa el lector compartido `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y esa URL oficial.
- También se revisó la portada de la sede, <https://majadas.sedelectronica.es/info.0>. Su bloque «Tablón de anuncios» repite avisos del tablón; no es otro listado independiente. No se encontró un archivo histórico público separado. El tablón accesible corresponde a los avisos expuestos actualmente.
- Captura en directo realizada el 2026-12-06 con `municipio.anuncios_runner.update` y `manifest._output_dir` establecido en `evidence/`: **13 avisos**, **2 páginas** (página inicial y 1 respuesta «Mostrar más»), **1 clic**, `truncated: false`, `complete: true`.
- Los 13 registros tienen título, URL oficial de vista previa y fecha de publicación documentada (2026-01-30 a 2026-12-03); además se conservan expediente, procedimiento, categoría y descripción cuando aparecen. El catálogo original devuelve 11 avisos en «Ayudas y Subvenciones» y 2 en «Anuncios»; las fechas observadas son 2026-01-30, 2026-02-04, 2026-07-02, 2026-09-16, 2026-10-28, 2026-11-05, 2026-12-02 y 2026-12-03. No se aplican filtros por materia.
- Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/board_page_1.html`, `evidence/board_page_2.xml` y `evidence/majadas-board-index.html`.

## Planeamiento municipal

- SITEX, Registro Administrativo de Instrumentos de Planeamiento Urbanístico: <https://sitex.juntaex.es/SITEX/ptofiguras/ripu>. Es un registro oficial de la Junta de Extremadura y constituye la fuente verificada del inventario de planeamiento; por ello `proyectos.enabled: true` y el adaptador produce proyectos vigentes.
- La página del registro enumera **9 instrumentos vigentes** que afectan a Majadas: 5 entradas municipales y 4 instrumentos de ámbito compartido que incluyen Majadas. Se conservan las entradas municipales y compartidas, referencia, número/fecha de registro, estado y enlace a la ficha SITEX. La fecha solo se incorpora si está publicada en el registro. Las entradas no vigentes no se incluyen en el inventario actual.
- La captura del inventario produjo 9 filas en `evidence/proyectos.jsonl`. La salida no afirma geometría ni preparación para publicación (`geometry_status: unavailable`, `publication_ready: false`). Evidencia del feed: `evidence/sitex-planning-register.html`.

## Alcance y exclusiones

- No se identificó un espejo provincial dedicado al tablón municipal ni un archivo oficial adicional. La sede enlaza al [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) y al [Diario Oficial de Extremadura](https://doe.juntaex.es/); sus boletines generales no se mezclan con el tablón municipal. El perfil de contratante también es un servicio independiente, no otro tablón municipal.
- No se verificó un registro público fiable de licencias; `licencias.enabled: false`. No se configuró agenda y `schedule.enabled: false`.
- La lectura completa se refiere a todas las páginas accesibles del tablón actual, no a avisos retirados de un archivo histórico, ya que no se encontró tal archivo público.
