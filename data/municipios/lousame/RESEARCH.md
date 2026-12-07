# Lousame — fuentes y cobertura

## Tablón municipal

- Fuente oficial: [Tablón de anuncios de la sede electrónica de Lousame](https://sede.lousame.es/sxc/es/informacion/tablon).
- La sede, alojada en la plataforma de la Diputación de A Coruña, es específica de Lousame. La versión gallega está en [Taboleiro de anuncios](https://sede.lousame.es/sxc/gl/informacion/tablon/).
- Cada aviso tiene una página individual bajo `/sxc/es/informacion/tablon/{año}/` y, cuando existen, adjunta documentos PDF en `/sxc/export/sites/lousame/recursos/downloads/Tablon/`.
- El listado presenta diez avisos por página y muestra las páginas 1–10, con el mensaje «Se muestran los 100 anuncios más recientes; use el buscador para localizar otros». El adaptador consulta las diez páginas y abre cada aviso para recuperar expediente y adjuntos. No aplica filtros de tema ni fecha.
- El portal ofrece búsqueda por texto y fechas. El adaptador consulta por años el archivo desde 2014, el año más antiguo hallado en el archivo público, además de todas las páginas del listado actual. Se comprobó que los años 2000–2013 no devolvían tarjetas; los rangos anuales recuperan también avisos fuera de los cien recientes. Todos los registros se deduplican por URL.
- La sede enlaza al [Perfil del contratante municipal](http://www.concellodelousame.gal/index.php/gl/concello/publicacions/77-publicacions/publicacions-menu/410-perfil-do-contratante), al servicio gallego de contratación, al [BOP de A Coruña](https://bop.dacoruna.gal/) y al DOG. Son feeds o boletines independientes; no se incorporan a la captura municipal del tablón. No se halló un espejo dedicado adicional del tablón.

## Planeamiento

- [SIOTUGA de la Xunta de Galicia](https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES) identifica para INE `15042` un «Plan xeral de ordenación municipal», con fecha `2004-12-29`, y acceso WMS. Se conserva como salida normal de proyectos/planeamiento.
- La [página municipal de Urbanismo](https://www.concellodelousame.gal/index.php/gl/areas-de-actuacion/urbanismo) describe atención e información urbanística, licencias y disciplina, pero no publica un inventario de licencias concedidas ni otro catálogo descargable de expedientes de planeamiento.
- Licencias y calendario quedan desactivados. No se asigna geometría al registro urbanístico.

## Captura local

Captura realizada con `municipio.anuncios_runner.update` el 2026-12-06, con `manifest._output_dir` apuntando al directorio `evidence/` solicitado.

- Feeds: tablón oficial castellano; sus enlaces de documentos públicos.
- Páginas de índice consultadas: página inicial y páginas 1–10 del listado actual, más rangos anuales 2014–2026 (13 búsquedas de archivo). Páginas de detalle consultadas: 390.
- Resultado: 390 avisos únicos, 390 con fecha publicada (2014-07-10 a 2026-12-04), 337 con expediente, 382 con adjuntos y 811 enlaces de adjuntos. La unión incluye los registros del archivo además de la ventana actual de cien avisos; `truncated=false`.
- Metadatos de listado: sección/departamento, título/asunto, descripción y fecha de publicación documentada. En detalles se extraen expediente y adjuntos disponibles. Las fechas se normalizan a ISO `YYYY-MM-DD`; no se infieren fechas ausentes.
- Las fechas de publicación se toman de las tarjetas y se normalizan a ISO. Los detalles pueden ofrecer justificantes con hora; estos enlaces se conservan como adjuntos.

Verificación: `python -m unittest municipio.test_lousame` y captura real con el Python del lote indicados en el encargo.
