# Investigación de Hermandad de Campoo de Suso

## Tablones y boletines municipales

Fuentes oficiales consultadas en lectura pública:

- [Tablón de anuncios municipal](https://campoodesuso.org/TABLON-DE-ANUNCIOS/): índice municipal de anuncios con documentos enlazados. La página reúne avisos de distintas materias y secciones históricas; el adaptador conserva todos los documentos enlazados, incluidos los guardados en carpetas heredadas como `TABLON`, `BOC`, `ORDENANZAS`, `ordPASTOS` y `NOTICIAS`. Las publicaciones BOC incluidas son las que el propio tablón municipal lista; no se consulta el BOC general.
- [Sede electrónica municipal](https://sedehermandadcampoosuso.simplificacloud.com/): la web municipal enlaza desde aquí el tablón de edictos electrónico. En la consulta verificada el tablero ABSIS estaba accesible, tenía la estructura y el estado de listado de la aplicación, pero no mostraba avisos; el estado del GridView confirmaba cero filas. El lector lo vuelve a consultar y suma cualquier fila pública que aparezca.
- [Perfil del contratante municipal](https://campoodesuso.org/PERFIL-DEL-CONTRATANTE/): enlace útil para contratación, separado del tablón. No se integra como otra fuente de anuncios porque es un servicio independiente de contratación.

## Captura y cobertura

La captura en vivo se ejecutó mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. El resultado fue **47 avisos/documentos** del índice municipal y **0** filas actuales de la sede electrónica; tras deduplicar adjuntos repetidos, la unión contiene 47 registros. El estado (`evidence/anuncios_state.json`) indica `complete: true`, `clicks: 0` y `rows: 47`.

Se visitaron cuatro páginas públicas únicas: el índice municipal, la portada de la sede, su página de inicio de servicios y el tablón ABSIS. El índice municipal no ofrecía control de paginación ni un enlace de archivo adicional; se siguieron todos sus documentos. El lector sigue la página siguiente en ambas fuentes si se publica en el futuro y marca la captura incompleta si una página falla, se repite o se alcanza el tope.

Los documentos contienen títulos, URL de origen y uno o más adjuntos (47 enlaces de documento tras deduplicar las copias de icono y texto). El índice publica encabezados temáticos que se conservan como `categoria`; no expone en la lista campos independientes de procedimiento, expediente, descripción, fecha de publicación ni fecha de fin. Doce avisos tienen una fecha de referencia explícita en el encabezado de su grupo, normalizada en `fecha_referencia`: 2026-07-14 (2), 2026-06-24 (2) y 2026-05-27 (8). No se asignaron esas fechas a publicación o vencimiento. El pipeline marca las 47 capturas con `clase: pendiente`.

La cobertura comprende todo el contenido enlazado desde la página pública del tablón y las filas visibles en la sede electrónica pública. No se detectó una página de archivo o paginador adicional; por ello no se afirma cobertura de avisos retirados o documentos históricos que ya no estén enlazados. No se encontró una fuente municipal adicional de boletín; el BOC general queda fuera del alcance.

## Planeamiento y proyectos

La página municipal de [Urbanismo](https://campoodesuso.org/EL-AYUNTAMIENTO/Urbanismo/) explica que son aplicables las Normas Subsidiarias de Ámbito Comarcal de la Cabecera del Ebro y enlaza documentación urbanística de consulta. No presenta un inventario verificable de expedientes o proyectos actuales ni un feed de publicaciones de planeamiento; por eso `proyectos.enabled` queda en `false`. Las licencias municipales tampoco disponen de un registro público verificado y permanecen desactivadas.
