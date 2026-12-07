# Els Poblets: fuentes y captura municipal

## Fuentes oficiales

- Tablón oficial de la Seu Electrònica (Gestiona): <https://elspoblets.sedelectronica.es/board/>. Es el listado municipal de avisos y edictos. El inicio de la sede enlaza al tablón y muestra una selección reciente; se usa el tablón completo, no el inicio.
- Portal municipal: <https://www.elspoblets.es/>. Enlaza la Seu Electrònica y ofrece actualidad municipal, pero no se identificó un segundo tablón o archivo de edictos separado.
- Trámites urbanísticos: <https://www.elspoblets.es/tramits/>. Es un catálogo de trámites y formularios, no un registro de actuaciones urbanísticas ejecutadas o proyectos publicados; por ello `proyectos.enabled` permanece en `false`.

La sede usa Gestiona. El lector compartido mantiene la sesión y pulsa «Veure'n més» (Wicket AJAX) hasta el final. No se filtra por tema, categoría ni fecha. En la primera página observada el listado incluía empleo, modificaciones presupuestarias, ordenanzas/contribuciones especiales y un estudio de detalle, lo que confirma que el tablón es transversal. Los links de vista previa de los anuncios son la fuente oficial de documentos y se conservan en cada registro.

No se encontró una opción pública de archivo histórico en la sede o en el portal municipal durante la revisión; el enlace «Tauler d'anuncis» vuelve al mismo tablón. El BOP de Alicante es un boletín provincial general (y la contratación puede residir en servicios independientes), no una réplica municipal del tablón, por lo que ambos quedan fuera de esta captura. Se pueden consultar como fuentes distintas si se necesita esa cobertura.

## Cobertura de captura

Captura en vivo del 2026-12-06 mediante `municipio.anuncios_runner.update`: 40 avisos únicos en 3 respuestas (página inicial + 2 llamadas «Veure'n més»), `clicks: 2`, `complete: true`, `truncated: false`. Se preservaron las respuestas recibidas como `evidence/source-page-001.html` y `evidence/source-page-002.xml`–`003.xml`, además de `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Los 40 registros incluyen fecha de publicación (rango 2024-03-12–2026-12-04), expediente, procedimiento, categoría, descripción y URL de vista previa del documento. Ninguna fila observada publicó fecha de fin. `complete` solo es verdadero si el lector llega al final sin detectar límite o fallo. Las fechas se copian únicamente si aparecen en la fila original. La selección mostrada por el inicio es reciente y no se considera un archivo completo.

No se ha verificado un feed oficial independiente de planeamiento/proyectos ni un registro de licencias concedidas. La presencia de avisos urbanísticos en el tablón se conserva dentro de anuncios, sin inferir un inventario de proyectos o licencias.
