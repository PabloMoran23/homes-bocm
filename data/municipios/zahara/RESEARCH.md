# Zahara de la Sierra — INE 11042

## Anuncios oficiales

Fuente primaria: [Tablón de anuncios de la sede electrónica de Zahara](https://zahara.sedelectronica.es/board/), plataforma esPublico Gestiona. Se configura el lector compartido (`anuncios.enabled: true`); este conserva todas las filas visibles sin filtrar por materia. Captura en vivo realizada el 6 de diciembre de 2026 con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`.

La respuesta HTTP 200 contenía una página del tablón, cuatro filas y ningún control «Mostrar más». El lector visitó la portada una vez (`clicks: 0`), guardó **4 avisos** y marcó `complete: true`, `truncated: false`. Las cuatro categorías originales son Presupuesto y los procedimientos son Elaboración y Aprobación del Presupuesto o Modificaciones Presupuestarias. La sede no expuso campos de fecha de fin ni adjuntos separados; cada fila enlaza al documento mediante su URL pública `preview-document`.

| Título | Publicación | Expediente | Categoría | Procedimiento |
| --- | --- | --- | --- | --- |
| 15 - Anuncio para información pública - Aprobación definitiva | 2026-12-03 | 526/2026 | Presupuesto | Elaboración y Aprobación del Presupuesto |
| 14 - Anuncio - BOP - Aprobación definitiva 542_19_2026 | 2026-12-02 | 542/2026 | Presupuesto | Modificaciones Presupuestarias |
| 14 - Anuncio - BOP - Aprobación definitiva 542_20_2026 | 2026-12-02 | 542/2026 | Presupuesto | Modificaciones Presupuestarias |
| Anuncio Informacion Publica 542-18-2026 | 2026-12-02 | 542/2026 | Presupuesto | Modificaciones Presupuestarias |

Los cuatro registros y `anuncios_state.json` están preservados en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Cada ID incluye el identificador de documento Gestiona estable; las fechas son las que constan en la tabla. Ningún tipo de anuncio se descartó por su tema.

## Fuentes revisadas y límites

- La portada de la sede ([inicio](https://zahara.sedelectronica.es/info.0)) identifica el Tablón de anuncios y enlaces generales al BOE, BOJA y Boletín Oficial Provincial. Su vista indexada mostraba el texto vacío, pero el acceso anónimo vivo al tablón respondió correctamente con los cuatro registros anteriores; prevalece la lectura directa.
- No se encontró un archivo histórico ni otro listado municipal dedicado a anuncios dentro de la sede. El tablón de Gestiona observado es el listado público que se captura; no se afirmó cobertura de avisos ya retirados.
- La web municipal publica también [noticias](https://www.zaharadelasierra.es/noticias) y [últimas noticias](https://www.zaharadelasierra.es/ultimas-noticias). Son páginas editoriales de noticias municipales, no otro tablón o gaceta oficial dedicada; se dejan como referencia útil y no se mezclan en la captura formal de avisos.
- El [Boletín Oficial de la Provincia de Cádiz](https://www.bopcadiz.es/) es un boletín provincial general, no una réplica dedicada a Zahara. El portal enlaza al [perfil del contratante](https://zahara.sedelectronica.es/contractor-profile-list), que es un servicio separado de contratación. Ambos quedan fuera de esta captura por alcance; los enlaces permiten consulta directa.
- La Diputación mantiene una [página específica de planeamiento de Zahara](https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/zahara-de-la-sierra/) y un [espacio del PBOM](https://www.dipucadiz.es/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/zahara-de-la-sierra/pbom/). La primera identifica como vigente el PGOU de 2007 e informa de asistencia para un PBOM; en el espacio del PBOM los documentos de la fase preparatoria aparecen «pendiente» y las fases posteriores no iniciadas. Además, su aviso legal dice que el material allí alojado no es documentación oficial. No constituye por ahora un feed verificable de publicaciones de planeamiento; por eso `proyectos.enabled: false`.

No se detectaron bloqueos en la fuente primaria. La consulta refleja el tablón vigente completo que la sede ofreció durante esta lectura, no un archivo histórico ni el BOP provincial general.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_zahara` ejecutó correctamente la prueba determinista de lectura multipágina, que conserva tanto una fila de planeamiento como un aviso no urbanístico en la segunda página simulada.
