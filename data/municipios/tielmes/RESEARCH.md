# Tielmes: fuentes oficiales y cobertura

## Anuncios

Fuente primaria y tablón oficial identificado por la web municipal: [Tablón de anuncios de la sede electrónica](https://tielmes.sedelectronica.es/board/). La propia [página municipal sobre la sede](https://www.tielmes.es/sede-electonica) identifica `https://tielmes.sedelectronica.es` como sede del Ayuntamiento. Es Gestiona, por lo que el manifest usa el lector compartido.

La lectura en vivo del 2026-12-06 devolvió 2 anuncios, 0 clics de paginación y `truncated=false` (lectura completa según el lector). El tablero en esa fecha no exponía enlace «Mostrar más» ni paginador. La portada de la sede (`https://tielmes.sedelectronica.es/info.0`) repite esos dos anuncios recientes; no se observó un archivo histórico de anuncios expuestos ni un segundo espejo dedicado. Se conservaron en `evidence/tielmes/source/` las respuestas HTML de la portada y tablero, los dos documentos de vista previa y los PDF. El resultado JSONL/state está en `evidence/`.

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría | Descripción |
| --- | --- | --- | --- | --- | --- |
| 2026-11-24 | 16.3 Anuncio baremación | 191/2026 | Selecciones de Personal y Provisiones de Puestos | Empleo Público | Anuncio Baremación proceso selectivo auxiliares administrativos |
| 2026-10-28 | 15.3 Anuncio resultado segundo ejercicio fase opositora | 191/2026 | Selecciones de Personal y Provisiones de Puestos | Empleo Público | Anuncio resultado segundo ejercicio fase opositora proceso auxiliares administrativos y plazo para aportación de méritos |

Los enlaces fuente individuales son [anuncio de baremación](https://tielmes.sedelectronica.es/preview-document/1106b0e7-6686-4752-8e4c-6c9bee662779) y [resultado del segundo ejercicio](https://tielmes.sedelectronica.es/preview-document/5e236159-07de-428c-ad56-5309149bda93). Cada vista previa incluye un PDF en un visor; se guardaron ambos PDF en `evidence/tielmes/source/`. La URL estable de vista previa es la que el lector compartido entrega para cada documento. No se publica fecha de fin.

La web municipal también presenta páginas de noticias tituladas [Bandos y Anuncios](https://www.tielmes.es/bandos-y-anuncios), [Otros anuncios](https://www.tielmes.es/otros-anuncios) y [Empleo público](https://www.tielmes.es/empleo-publico), además de un [Perfil del contratante](https://www.tielmes.es/perfil-del-contratante). La inspección de la estructura pública verificó que estas son páginas temáticas/informativas o enlaces a contratación, no un tablón municipal alternativo con un listado de edictos y archivo de exposición. No se combinan con el tablón para evitar convertir noticias generales, documentos informativos o una plataforma de contratación separada en anuncios publicados en el tablón. Son enlaces útiles para consulta y no forman parte del alcance de esta captura. El BOCM general tampoco se captura: no es un espejo dedicado a Tielmes.

La captura no filtra por tema. La categoría de los dos registros en esta lectura resulta de lo publicado por el propio tablón, no de una selección del adaptador. Al actualizar, las altas quedan pendientes de clasificación por la canalización compartida.

## Planeamiento y proyectos

La página municipal [Normas urbanísticas](https://www.tielmes.es/normas-urbanisticas) dirige al [visor oficial de planeamiento de la Comunidad de Madrid](http://www.madrid.org/cartografia/planea/planeamiento/html/visor.htm), que permite consultar la normativa vigente buscando Tielmes. Es una consulta del planeamiento aprobado, no un inventario de proyectos municipales, hitos de ejecución o expedientes de desarrollo que se pueda capturar como feed de proyectos. La página municipal de [Concentración parcelaria](https://www.tielmes.es/registro) publica dos documentos adjuntos, pero no funciona como un inventario fiable de proyectos de urbanismo. Por ello `proyectos.enabled=false`; la cobertura de proyectos no está verificada y no se generan proyectos inferidos. `licencias.enabled=false` por ausencia de registro público fiable. `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Evidencia y validación

- URLs consultadas: tablero y portada de sede; página municipal que identifica la sede; páginas municipales Bandos y Anuncios, Otros anuncios, Empleo público, Perfil del contratante, Normas urbanísticas y Concentración parcelaria.
- Páginas de exposición leídas: tablero Gestiona (1); portada de sede (1, espejo de los dos avisos recientes). El tablero no indicó páginas adicionales y la lectura completa de Gestiona reportó 0 clics. La preservación añadió las dos páginas de vista previa y descargó los dos PDF embebidos.
- Pruebas deterministas: `python -m unittest municipio.test_tielmes` cubre el análisis del anuncio no urbanístico publicado por la sede y una lectura simulada con dos páginas.
- Captura en vivo: ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Resultado: 2 filas, `complete=true`, sin paginación pendiente; JSONL/state conservados directamente en `evidence/`.
