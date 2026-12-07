# Lumbier — fuentes municipales

## Tablón de anuncios

- Fuente oficial capturada: [Tablón de anuncios de la sede electrónica](https://lumbier.sedelectronica.es/board/).
- La sede enlaza el tablón bajo «Publicidad» y la página capturada se identifica como «Sede Electrónica de Lumbier - Tablón de anuncios». Es Gestiona (`lumbier.sedelectronica.es`), por lo que `anuncios.enabled: true` usa el lector común y conserva sus identificadores estables, categorías y procedimientos originales.
- Lectura en vivo del 2026-12-06: una página, 1 aviso, 0 clics de paginación, `truncated: false`. El tablero indica «Mostrando: Todos» y no expone un enlace de archivo ni un botón «Mostrar más» en esta captura. Al no haber paginación ofrecida, la lectura quedó completa.
- Aviso capturado: «INFORMACIÓN PÚBLICA», expediente `323/2026`; procedimiento `Licencias de Actividad`; categoría original `Anuncios`; publicación `2026-11-05`; descripción: modificación de la Autorización Ambiental Unificada de Industrias Cárnicas Navarras, S.A. por proyecto de instalación híbrida de autoconsumo sin excedentes. La fila enlaza el documento en <https://lumbier.sedelectronica.es/preview-document/658ec409-ced5-425b-b5e8-3ca4fd453d39>. No se encontró fecha de fin explícita en la fila.
- La sede también enlaza [Portal de transparencia](https://lumbier.sedelectronica.es/transparency), [Urbanismo](https://lumbier.sedelectronica.es/citizen-service/b869b9f2-e0c7-4120-b80c-206051fca3c6) y [Contratación Pública](https://lumbier.sedelectronica.es/contractor-profile). Urbanismo muestra trámites (por ejemplo, licencia de obra menor), no un inventario de planeamiento; el perfil de contratante es un servicio separado y no se incorpora al tablón municipal.
- La web municipal mantiene una sección paginada de [Noticias](https://lumbier.com/noticias/), con entradas editoriales y enlaces a documentos, pero no la presenta como tablón ni como espejo dedicado de sus anuncios. Se revisaron sus páginas 1 y 2 y los enlaces de navegación de la portada; no apareció otro tablón municipal dedicado. Se conserva como referencia útil, sin mezclar el archivo general de noticias con las publicaciones del tablón. El [Boletín Oficial de Navarra](https://bon.navarra.es/) es el boletín general de la Comunidad Foral y no un boletín exclusivamente municipal, por lo que queda fuera de esta captura.
- Sin huecos de lectura detectados en el tablón vigente. El tablero es una vista de anuncios actualmente publicados; no anuncia un archivo histórico. No se infiere que los anuncios retirados sigan disponibles.

## Planeamiento y proyectos

- Se revisaron la portada municipal, el servicio Urbanismo de la sede y las secciones de Noticias y Ordenanzas enlazadas desde la web municipal. No se encontró un inventario o feed fiable y actual de expedientes de planeamiento municipal; las páginas disponibles son noticias generales, trámites o normativa. Por ello `proyectos.enabled: false`. Esto limita proyectos al margen de la captura de anuncios.
- `licencias.enabled: false`: no se verificó un registro público de licencias concedidas. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Evidencia local y pruebas

- `evidence/lumbier-board.html`: respuesta íntegra del tablón.
- `evidence/lumbier-sede-home.html`, `evidence/lumbier-urbanism.html`: portada de sede y servicio Urbanismo.
- `evidence/lumbier-municipal-home.html`, `evidence/lumbier-municipal-news-page-1.html`, `evidence/lumbier-municipal-news-page-2.html`: portada y primeras dos páginas del archivo general de noticias.
- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: resultado de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`; estado completo, 1 fila.
- `python -m unittest municipio.test_lumbier`: 2 pruebas correctas. Las pruebas ejercitan dos páginas simuladas del lector Gestiona e incluyen un aviso de empleo (no urbanismo), además del aviso de información pública.
