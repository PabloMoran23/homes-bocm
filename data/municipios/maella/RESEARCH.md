# Maella — investigación de fuentes municipales

## Tablón oficial

- Fuente consultada: [Tablón de anuncios de la sede electrónica de Maella](https://maella.sedelectronica.es/board/).
- Plataforma Gestiona de esPublico; se configura el lector compartido `municipio.gestiona_board`, que conserva todos los anuncios sin filtros temáticos y sigue las páginas «Mostrar más» de Wicket.
- La página pública servida durante la captura mostró un anuncio. `read_board` recorrió la lista sin clics de paginación y devolvió `truncated=false`.
- Aviso capturado: «BOA 10-11-2026», categoría original `Anuncios`, procedimiento `Licencias Urbanísticas`, expediente `3/2021`, publicación `2026-11-11`; descripción sobre información pública de una autorización de línea eléctrica. La fecha ISO se obtuvo de la fecha de publicación declarada en la fila. El aviso es un anuncio urbanístico, pero la captura no filtra por tema.
- La propia ficha oficial del [aviso](https://maella.sedelectronica.es/preview-document/1ce81307-15fd-46be-ba15-99f913ac49be) expone título y descripción. La fila del tablón enlaza a la ficha oficial; esa ficha expone un PDF con «Descargar una copia». La URL del visor PDF aislada devolvió HTTP 403, pero el enlace de descarga oficial funcionó en una sesión pública de solo lectura y el documento quedó preservado como evidencia.
- La página del tablón enlaza a este listado vigente y no presenta enlaces ni controles de archivo histórico separados. No se ha identificado un archivo municipal dedicado adicional. La web municipal [maella.es](https://maella.es/) publica contenido institucional y actas, pero no se verificó en ella un listado de avisos equivalente al tablón. El [portal de transparencia](https://maella.cumpletransparencia.es/Maella/Institucional) es un portal temático, no un archivo de tablón.
- No se incluye el BOPZ general de la Diputación de Zaragoza ni el perfil de contratante como feeds de anuncios municipales: son publicaciones o servicios separados, no espejos dedicados del tablón municipal. El BOPZ sirve como enlace útil para publicaciones provinciales, pero queda fuera del alcance de captura.

## Planeamiento y otros outputs

- No se verificó un feed municipal fiable de planeamiento que permita conservar un inventario actual y completo. El portal municipal publica actas/documentos puntuales y estas pueden remitir a información pública en el BOPZ o en la sede, pero no ofrecen un registro municipal de proyectos identificable con cobertura suficiente. Por ello `proyectos.enabled=false`.
- `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false` según el alcance de esta investigación.

## Evidencia y cobertura observada

- Endpoint leído: `https://maella.sedelectronica.es/board/` (HTTP 200; listado HTML público).
- Filas leídas en la captura local: 1; anuncios emitidos: 1; clics de paginación: 0; fechas documentadas: 1; expediente/procedimiento/categoría/descripción presentes: sí. Adjuntos enlazados directamente en la fila: ninguno; la ficha enlazada expone el PDF original. El enlace de detalle es absoluto y HTTPS.
- La respuesta del servidor quedó preservada en `evidence/maella-board.html`, `evidence/maella-notice.html` y `evidence/maella-notice.pdf`; la salida del lector y el estado en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- No se observó truncamiento, error de página ni límite de lector. La cobertura se refiere al listado público vigente ofrecido por la sede durante la captura; no incluye avisos ya retirados que el sitio no ofrezca en un archivo.

## Pruebas

`python -m unittest municipio.test_maella` verifica el contrato del lector compartido con un anuncio no urbanístico y la unión de filas de varias páginas simuladas, sin red.
