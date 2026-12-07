# Altura: fuentes municipales

Revisión y captura en vivo: 2026-12-07.

## Tablón y boletines

- Fuente primaria: [Tablón de anuncios de la sede electrónica oficial de Altura](https://altura.sedelectronica.es/board/). Es una sede Gestiona (`altura.sedelectronica.es`); el manifest activa `anuncios.enabled` y fija esta URL oficial. `AlturaAyuntamientoAdapter` utiliza el lector compartido Gestiona, que sigue las páginas AJAX y deduplica por ID estable de sede y documento.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: 1 anuncio; 0 clics de paginación; `truncated=false` y `complete=true`. El board devolvió una sola fila visible y no ofreció control «Mostrar más», error, ni enlace a archivo histórico. La captura está guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Registro observado: “DECRETO 2026-0329 [DECRETO LISTA DEFINITIVA + TRIBUNAL + PRIMER EJERCICIO]”; expediente `636/2026`; procedimiento `Selecciones de Personal y Provisiones de Puestos`; categoría original `Anuncios`; descripción “PROCESO SELECTIVO POLICÍA LOCAL LISTA DEFINITIVA + PRIMER EJERCICIO + TRIBUNAL”; publicación `2026-10-30`. El enlace público de documento es https://altura.sedelectronica.es/preview-document/4a6e7fd4-ce1a-4883-b4b9-387d215e139a. La fila es empleo público y se conserva sin filtrar junto a cualquier otra categoría.
- No se encontró una gaceta municipal ni un archivo público histórico independiente enlazado desde la sede o el sitio municipal en esta revisión. El Boletín Oficial de la Provincia de Castellón y el perfil/plataforma de contratación son fuentes generales separadas y quedan fuera de esta captura municipal.

## Planeamiento

- El Ayuntamiento ha publicado documentación de planeamiento en [su web municipal](https://www.altura.es/sites/L01120120/files/2022-02/20220208_21033_EIP_red_F.pdf), incluyendo un documento de Estudio de Integración Paisajística que identifica las Normas Subsidiarias como marco urbanístico. Ese documento es una publicación documental, no un registro/feed fiable de expedientes municipales actualizado y completo.
- La [consulta de planeamiento de la Generalitat Valenciana](https://desarrollo.vaersa.org/Planificacion/LOTUPList) es una fuente oficial regional, pero la entrada de Altura figura pendiente y no proporciona un feed verificado de publicaciones municipales que podamos capturar como proyectos. Por ello `proyectos.enabled=false`; la cobertura de proyectos/planeamiento no se afirma como completa.
- `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`. No se añade ni infiere geometría o coordenadas.

## Limitaciones verificadas

La captura representa los anuncios que el tablón oficial expone actualmente. No se halló un archivo histórico del tablón en las páginas municipales revisadas; anuncios ya retirados de la vista actual no quedan cubiertos. La lectura actual fue accesible y completa según la señal del tablón; si en lecturas futuras falla una página o se alcanza el tope de paginación, el lector compartido marca `truncated`.
