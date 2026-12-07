# Belmonte de Miranda: fuentes y cobertura

## Tablón municipal

- Tablón oficial Gestiona: <https://belmontedemiranda.sedelectronica.es/board/>. La sede carga la lista pública con la tabla `AdvertisementBoardListPanel` y el enlace Wicket «Mostrar más»; se usa el lector compartido `municipio.gestiona_board`, que conserva cada fila y sigue las páginas AJAX con la sesión pública.
- Acceso municipal desde la página de información pública: <https://www.belmontedemiranda.es/documentos-sometidos-a-informacion-publica>. La página remite expresamente al mismo tablón y muestra un documento administrativo estático; no presenta un listado independiente de anuncios. La página de selección de personal también remite al mismo tablón: <https://www.belmontedemiranda.es/seleccion-de-personal-y-provision-de-puestos>.
- Captura local realizada el 2026-12-06: 35 avisos de 2 páginas (página inicial y 1 respuesta «Mostrar más»), 0 fallos, `truncated=false` y `complete=true`. Los 35 incluyen las categorías originales: Empleo Público (14), Anuncios (11), Bandos (4), Ayudas y Subvenciones (3), Ordenanzas y reglamentos (3). No se filtraron asuntos.
- La sede suministró fecha de publicación en los 35 avisos: desde 2011-02-18 hasta 2026-12-02. Ninguno mostró fecha de fin ni enlaces de adjuntos separados en las filas; las URL públicas `preview-document` de cada aviso sí se conservaron. También se conservaron título, expediente, procedimiento, categoría y descripción cuando el tablón los ofrece. Identificadores Gestiona usan el host oficial y el UUID del documento.
- Evidencia de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

No se encontró un archivo independiente del tablón en el sitio municipal: las páginas temáticas enlazadas devuelven al tablón Gestiona. No se captura el BOPA general ni un servicio de contratación independiente. El BOPA enlazado desde la ficha urbanística que sigue se usa como referencia del planeamiento, no como feed de anuncios municipales.

## Planeamiento municipal

- Página municipal de Urbanismo: <https://www.belmontedemiranda.es/urbanismo>. Expone el Catálogo Urbanístico y la Memoria del Documento de Prioridades del Plan General, además de cartografía/documentos asociados. El adaptador conserva los dos documentos principales enlazados, sin fechas ni aprobación no acreditadas.
- Registro de Planeamiento y Gestión Urbanística del Principado (ficha municipal ID 349): <https://www54.asturias.es/rpgur/action/gestionConsulta?idInstrumento=349&method=retrieve>. Es el feed oficial verificable de planeamiento vigente: «Normas Subsidiarias de Planeamiento Municipal de Belmonte de Miranda - vigentes», expediente OT-178/98, estado «Vigente». La ficha documenta acuerdo de aprobación definitiva 2000-02-15, publicación BOPA de aprobación definitiva 2000-04-11 y publicación BOPA del texto refundido 2001-02-13. El vínculo de esta última publicación es <https://sede.asturias.es/bopa/2001/02/13/20010213.pdf>.
- Se conserva la publicación de aprobación definitiva en `fecha_publicacion` y la del texto refundido por separado en `fecha_texto_refundido`; ninguna de esas fechas se traslada a los avisos del tablón.
- Inventario local actualizado del adaptador: `evidence/proyectos.jsonl` (3 registros: 2 documentos municipales de prioridades y la ficha vigente RPGUR). No se infieren geometría ni fechas para los documentos de prioridades; `publication_ready=false`.

## Cobertura pendiente

La captura cubre el tablón municipal y la documentación de planeamiento que publican el Ayuntamiento y el registro autonómico. La página municipal de Urbanismo enlaza documentos de prioridades, pero la fecha y el estado administrativo actual de esos documentos no aparecen en la página, por lo que se guardan como documentos de planeamiento sin inventar aprobación o publicación. El visor cartográfico RPGUR se enlaza desde la ficha, pero esta extracción no genera geometrías. Licencias y calendario permanecen desactivados; no se ha verificado un registro público fiable de licencias.
