# Cambil — INE 23018

Verificación en vivo: 2026-12-06.

## Tablón municipal

Fuente oficial principal: https://cambil.sedelectronica.es/board/ — HTTP 200,
tablón Gestiona público. Se leyó con `municipio.gestiona_board.read_board`, que
conserva categoría, procedimiento, expediente, descripción, fechas publicadas,
identificador documental y enlace de vista previa. La captura en vivo devolvió
**11 avisos**, en una página, sin truncamiento (0 clics de paginación). Incluye anuncios no urbanísticos
(por ejemplo padrón fiscal, actividades deportivas y proceso selectivo), además
de urbanismo y otros asuntos: no hay filtro temático.

La sede municipal raíz y `/info.0` devolvieron redirecciones encadenadas (HTTP
302), pero el tablón directo respondió correctamente. No se encontró una opción
de archivo histórico separada en la página del tablón inspeccionada; esta vista
representa la lista pública expuesta por Gestiona. No se añaden los edictos del
BOP de Jaén como fuente del tablón: el BOP provincial es una publicación distinta.
La Diputación mantiene información provincial de planeamiento en
https://www.dipujaen.es/conoce-diputacion/areas-organismos-empresas/areaF/urbanismo/planeamiento/;
no se verificó allí un feed de expedientes municipales completo y actualizado
para Cambil.

Las 11 filas de esta captura incluyeron fecha de publicación, expediente,
procedimiento, categoría, descripción e identificador documental. Las fechas
observadas fueron 2025-01-07, 2026-10-28, 2026-11-18, 2026-11-20,
2026-11-27 y 2026-12-03. No había fecha de fin documentada. Cada fila tiene
enlace oficial a su vista previa documental; la categoría original fue
«Anuncios» en 10 filas y «Urbanismo» en 1.

## Proyectos y cobertura

No se encontró una fuente municipal fiable que enumere de forma completa los
proyectos urbanísticos; por ello `proyectos.enabled: false`. Se localizaron como
referencias de planeamiento histórico el Plan General de Cambil (1989) en el
registro estatal de planeamiento y publicaciones de modificaciones en BOJA/BOP,
pero son documentos/publicaciones de archivo, no un feed municipal de proyectos.
Enlaces: https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/2024_06_27_andalucia.pdf
 y https://www.juntadeandalucia.es/boja/2015/23/31. Licencias y calendario
permanecen desactivados. No se inventan coordenadas.

## Evidencia local y validación

La ejecución solicitada de `municipio.anuncios_runner.update` escribió
`anuncios.jsonl` y `anuncios_state.json` en `evidence/`, usando
`manifest._output_dir = evidence/`. Los tests deterministas verifican un aviso
no urbanístico y el recorrido de una segunda página Wicket con el lector
compartido.
