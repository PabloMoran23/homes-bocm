# Trasmiras: fuentes oficiales y cobertura

## Tablón municipal

- Fuente principal: [Taboleiro de anuncios de la sede electrónica de Trasmiras](https://trasmiras.sedelectronica.gal/board/).
- La sede identifica el servicio como esPublico Gestiona. Se configura el lector compartido `municipio.gestiona_board` mediante `anuncios.enabled: true` y la URL oficial `anuncios.board_url`; el adaptador municipal sigue declarado en `portal.adapter`.
- La página municipal de inicio [muestra los tres anuncios más recientes y enlaza “Máis publicacións” al tablón](https://trasmiras.sedelectronica.gal/info.0). La lectura del tablón recuperó **8 anuncios en 1 página**, con **0 solicitudes de continuación**, sin errores y `truncated: false`. No se ofrece un control de paginación ni un archivo público de anuncios retirados en el tablón inspeccionado.
- La captura incluyó todas las filas visibles, sin filtrar por materia: empleo, bandos, avisos y otros anuncios. Las fechas expresamente publicadas abarcan desde `2025-01-10` hasta `2026-11-26`. Se recibieron título, expediente, procedimiento, categoría original, descripción, fecha de publicación y enlace de vista del documento. La fuente no mostraba fecha de fin. Los ocho registros quedaron con `clase: pendiente`.
- Como comprobación adicional, [la sección “Sede electrónica” del sitio municipal](https://trasmiras.opennemas.com/sede-electronica/) indica que no tiene contenidos. No es un tablón adicional. La sede enlaza al [BOP de Ourense](https://bop.depourense.es/portal/), pero es el boletín provincial general, no un espejo municipal dedicado; queda fuera de esta captura. El perfil de contratante enlaza a la plataforma independiente de contratación, también fuera de alcance.

## Planeamiento y proyectos

- Feed oficial verificado: [SIOTUGA — planeamiento urbanístico](https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES) identifica Trasmiras por INE `32082` y permite abrir su [inventario municipal](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32082).
- Se consultaron las cuatro listas públicas que muestra el cliente SIOTUGA: planeamiento general (`idclase=14`), planeamiento de desarrollo (`13`), histórico (`16`) y delimitaciones de núcleos rurales (`18`). El feed devolvió **4 instrumentos**:
  - `PLAN XERAL DE ORDENACIÓN MUNICIPAL DO CONCELLO DE TRASMIRAS`, aprobado `2019-01-08`, publicado en DOG `2019-02-01`.
  - `PEID CEMITERIO EN VILASECA`, aprobado `2024-06-27`, publicado en DOG `2024-07-16` y BOP `2024-09-04`.
  - `DELIMITACIÓN DE SOLO URBANO`, aprobado `1985-04-16`, BOP `1985-05-13`.
  - `DE ESCORNABOIS, NA PARROQUIA DE ESCORNABOIS`, aprobado `2013-06-26`, publicado en DOG `2013-08-08`.
- El PXOM dispone además de su [publicación oficial en el DOG](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/TRASMIRAS/documents/28151no001.pdf). SIOTUGA sirve el inventario como solicitudes públicas JSON iniciadas desde la página municipal; el adaptador conserva las fechas entregadas y usa IDs estables `siotuga-32082-<id>`.
- La cobertura de proyectos corresponde al inventario oficial de instrumentos de planeamiento; no se verificó un registro municipal de proyectos urbanísticos en tramitación distinto de este inventario. No se inventan geometrías.

## Evidencia local y verificación

Se conservaron en `evidence/` las respuestas HTML del inicio y tablón, una vista oficial de documento, las respuestas SIOTUGA y el JSON normalizado del inventario. La captura en vivo de `municipio.anuncios_runner.update` escribió `anuncios.jsonl` y `anuncios_state.json` en ese directorio: 8 filas, 0 continuaciones, completa. El lector compartido y el adaptador de planeamiento se cubren con pruebas deterministas; se probó también una secuencia simulada de tres páginas para asegurar que la paginación Wicket recopila las filas de cada página.
