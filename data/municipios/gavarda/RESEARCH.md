# Gavarda (46130): fuentes y cobertura

## Anuncios municipales

- Fuente capturada: [Tablón de anuncios de la sede electrónica](https://gavarda.sedelectronica.es/board/).
- Plataforma Gestiona (`gavarda.sedelectronica.es`); `anuncios.enabled: true` y URL oficial fijada en el manifest. Se usa `municipio.gestiona_board.read_board`, sin filtros de texto, tema ni fecha. La opción visible «Todos» incluye todas las categorías del tablón. Al abrir sus opciones, la sede enumeró: Anuncios, Ayudas y Subvenciones, Bandos, Empleo Público, Ordenanzas y reglamentos, Órganos de gobierno, Presupuesto y Urbanismo.
- Lectura en directo del 2026-12-07: una página HTML del tablón, cero peticiones «Mostrar más», una fila y cero truncamientos. El tablón no mostró enlace a más páginas ni opción de archivo histórico. El registro devuelto fue «Llista definitiva de candidats a jurats 2025-2026», publicado el 2025-01-21; expediente `695/2024`; procedimiento «Certificados o Informes»; categoría «Anuncios»; descripción «Llista definitiva dels candidats a Jurado 2025-2026.»; documento `6236751c-af22-4301-a1a9-f6806cec1a80`. Se guardó con clase pendiente de clasificación.
- Se conserva la respuesta HTML del tablón en `evidence/gavarda-board.html`; el resultado de la captura está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. `complete: true` refleja la lista completa que expone hoy la sede; no afirma cobertura de un archivo histórico que no aparece en la interfaz pública revisada.
- La sede enlaza su tablón desde la navegación principal. El [BOP de València](https://bop.dival.es/bop/) es útil para edictos que el Ayuntamiento publica en el boletín, pero es el boletín provincial general y no un espejo municipal dedicado; no se mezcla en esta captura. La Plataforma de Contratación del Sector Público tampoco se incorpora como tablón municipal.
- También se revisaron las páginas oficiales [Ajuntament](https://www.gavarda.es/va/ajuntament), [Notícies](https://www.gavarda.es/va/noticias) y [Transparència](https://www.gavarda.es/va/transparencia): enlazan con la sede y el portal de transparencia, pero no exponen un segundo tablón o archivo de edictos.

## Planeamiento / proyectos

- Ficha oficial localizada: [expediente de información pública del Pla Especial del Nucli històric de Gavarda](https://gavarda.sedelectronica.es/transparency/dd48775f-918f-46ff-97df-65545f54b1ac/), dentro del portal municipal de transparencia, apartado de planeamiento urbanístico. La ruta muestra el título y la referencia `PLE 30-09-2025`; se conserva como fecha de acuerdo explícitamente indicada en esa referencia. La misma actuación fue anunciada en el DOGV, pero el registro se toma del expediente municipal.
- La página ofrece cinco carpetas documentales (volúmenes I–IV y participación pública; 116 adjuntos según los contadores visibles). Sus documentos se despliegan mediante controles Wicket de la sede, no mediante enlaces directos en el HTML inicial. El adaptador conserva la ficha y su URL pública; no inventa geometría ni fechas de publicación. La salida local está en `evidence/proyectos.jsonl` con `publication_ready: false`.
- La cobertura de proyectos es puntual: el expediente citado es una fuente municipal verificable de planeamiento, no un inventario completo de todos los instrumentos vigentes. No se halló un listado municipal accesible y fiable que permita afirmar esa cobertura más amplia.
- Se conserva la respuesta HTML consultada en `evidence/gavarda-planning-transparency.html`.

## Validación

- `python -m unittest municipio.test_gavarda`: 1 prueba correcta. Usa respuestas HTML/XML simuladas para verificar que el lector compartido conserva una publicación no urbanística, sus metadatos y adjunto, y que sigue una segunda página.
- Captura real con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, `anuncios_runner.update` y `manifest._output_dir = evidence/`: estado `ok`, 1 aviso, 0 clics, `truncated: false`. Se verificó también la captura separada del expediente de planeamiento.
