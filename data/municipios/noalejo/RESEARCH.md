# Noalejo: fuentes y cobertura

## Fuentes oficiales revisadas

- Tablón municipal oficial, sede electrónica Gestiona: <https://noalejo.sedelectronica.es/board/>. La web municipal enlaza a esta dirección como «Tablón de Edictos»: <https://www.noalejo.es/>.
- Inicio de la sede electrónica: <https://noalejo.sedelectronica.es/>. Identifica los servicios de la sede y enlaza el tablón.
- Se comprobó el HTML del tablón y su paginador Gestiona. La lectura actualizada el 2026-12-06 presentó siete filas en una página, sin botón «Mostrar más»; el lector compartido terminó con `truncated=false`.
- La sede del Ayuntamiento y la web municipal no muestran una segunda lista oficial ni una opción de archivo histórico en la vista pública del tablón. Las rutas de archivo no anunciadas no se trataron como fuentes. No se halló un tablón municipal espejado por la Diputación; las menciones a `/Tablón` en el BOP consultadas se referían a otras corporaciones.
- El BOP de Jaén es un boletín provincial general y queda fuera de esta captura municipal. Es útil para localizar edictos publicados oficialmente, por ejemplo el [BOP-2026-1300 sobre el PRI de UE-3](https://bop.dipujaen.es/descargarws.dip?boletinSuplemento=0&ejercicioBop=2026&fechaBoletin=2026-04-01&numeroEdicto=1300&tipo=bop), pero no se mezcló con el tablón. El perfil de contratante separado tampoco se incorpora.

## Resultado de captura

Captura local a través de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`:

- URL leída: <https://noalejo.sedelectronica.es/board/>.
- Páginas: una página inicial; cero llamadas «Mostrar más».
- Registros: siete, todos con ID `gestiona-` basado en la identidad Gestiona y UUID del documento. No se filtraron por tema.
- Estado: completo según el paginador (`truncated=false`, `complete=true`). No había una lista de archivo anunciada por la sede.
- Fechas explícitas de publicación encontradas: 2026-11-19, 2026-11-16, 2026-11-13 (tres avisos), 2026-11-11 y 2022-01-25. La fuente muestra fecha de publicación, expediente, procedimiento, categoría, descripción y URL `preview-document`; no expone en la fila una fecha de fin ni enlaces adjuntos aparte de dicha vista documental.
- Las siete filas incluyen anuncios ajenos a urbanismo: bando de cobro de basura; ayudas/subvenciones; acta de selección de personal; y ordenanza fiscal del ICIO. Se conservaron también todas las filas clasificadas como Urbanismo.
- La respuesta HTML oficial se conserva en `evidence/noalejo-board.html`; los JSONL y el estado de la captura están en el mismo directorio.

## Planeamiento y licencias

La Diputación de Jaén ofrece un [inventario urbanístico «Desarrollo actual», diciembre de 2024](https://www.dipujaen.es/export/sites/default/galerias/galeriaDescargas/diputacion/dipujaen/infraestructuras-municipales/Urbanismo/DESARROLLO-ACTUAL_dic-24.pdf), con instrumentos y expedientes de Noalejo. Por su fecha y formato de inventario no demuestra ser un registro actual completo/incremental para un feed de proyectos; por eso `proyectos.enabled=false`. Los avisos de urbanismo del tablón sí quedan dentro de la captura general de anuncios. No se verificó un registro público fiable de licencias concedidas, así que `licencias.enabled=false`. `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Pruebas

`python -m unittest municipio.test_noalejo` comprueba una fila no urbanística, fechas/metadatos, y que el lector compartido acumula filas de páginas sucesivas. El paginador no estaba activo en la captura live porque las siete filas cabían en la página actual.
