# Cizur (INE 31076)

## Cobertura de anuncios

Fuente oficial consultada: [Tablón de anuncios de la Sede Electrónica de la Cendea de Cizur](https://cendeadecizur.sedelectronica.es/board/). La sede enlaza desde la [web municipal](https://cendeadecizur.es/) y ofrece el listado Gestiona con el botón «Más publicaciones». Se usa el lector común `municipio.gestiona_board`; no se filtra por tema, categoría ni antigüedad.

La captura local del 7 de diciembre de 2026 leyó la página inicial y realizó un clic AJAX de «Más publicaciones»: **21 avisos**, sin truncamiento. En los 21 registros la sede expuso título, expediente, procedimiento, categoría original, descripción, fecha de publicación, ID del documento y enlace oficial `preview-document`. No expuso fecha de fin ni enlaces de adjuntos separados en esta lista. Las fechas explícitas abarcaron **2023-07-14 a 2026-12-02**. Las categorías de origen incluyeron Anuncios (9), Presupuesto (5), Ayudas y Subvenciones (5), Bandos (1) y Ordenanzas y reglamentos (1). La captura conserva los campos publicados sin derivar fechas del título.

El HTML público revisado no ofreció enlace ni control de archivo histórico separado. La lista consultada es el tablón corriente y no se atribuye cobertura de anuncios retirados. La sede mostró la lista completa disponible mediante «Más publicaciones». No se incorporan el Boletín Oficial de Navarra general ni el Portal de Contratación de Navarra: son publicaciones/servicios generales, no un espejo municipal dedicado. El sitio municipal tiene páginas de ordenanzas y noticias, pero no se verificó en ellas otro índice oficial de anuncios con un archivo que amplíe el tablón.

## Proyectos y licencias

`proyectos.enabled: false`: no se encontró un feed municipal fiable de proyectos de planeamiento. La sede sí incluye anuncios de urbanismo y estos quedan recogidos íntegramente en el tablón. Las referencias a planeamiento y documentos en actas o publicaciones individuales no conforman un inventario de proyectos actualizable. `licencias.enabled: false`: no se verificó un registro público de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Verificación

- Tablón Gestiona: https://cendeadecizur.sedelectronica.es/board/
- Sede electrónica y catálogo: https://cendeadecizur.sedelectronica.es/info.0
- Web municipal (enlace de la sede): https://cendeadecizur.es/
- Índice municipal de ordenanzas: https://cendeadecizur.es/ayuntamiento/ordenanzas/

