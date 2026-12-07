# Villalgordo del Júcar — INE 02078

## Fuentes oficiales y alcance

- [Tablón electrónico vigente](https://villalgordodeljucar.sedipualba.es/tablondeanuncios/default.aspx), alojado en la sede electrónica oficial de Villalgordo del Júcar en Sedipualba.
- [Archivo público de anuncios publicados](https://villalgordodeljucar.sedipualba.es/tablondeanuncios/default.aspx?pub=false), enlazado desde la opción «Obtener certificados de publicación». El archivo usa un selector WebForms de 30 filas por página y expuso 22 páginas en la captura.
- [Anuncios del sitio municipal](https://villalgordodeljucar.es/anuncios/), página estática heredada con siete enlaces a documentos públicos. Se incluyen todos los enlaces; no se filtra por tema, municipio mencionado ni fecha.
- [Noticias y Anuncios](https://villalgordodeljucar.es/noticias-y-anuncios/), lista municipal de tres entradas; se incluyen las tres y se consultan sus páginas de detalle.
- [Bandos](https://villalgordodeljucar.es/bandos/), comprobada en vivo; declara «No hay bandos publicados».
- [RSS oficial del tablón](https://villalgordodeljucar.sedipualba.es/tablondeanuncios/tablon_rss.aspx), enlace ofrecido por la propia sede. El tablón paginado y su archivo son la captura principal; el RSS se considera un espejo auxiliar, no una fuente adicional necesaria para completar el conjunto.

El sitio municipal enlaza el tablón de Sedipualba como tablón de anuncios. El perfil del contratante apunta a la Plataforma de Contratación del Sector Público y el portal municipal enlaza el [Boletín Oficial de la Provincia de Albacete](https://www.dipualba.es/bop/). Son servicios generales separados, no tablones ni archivos de ediciones dedicados exclusivamente a Villalgordo del Júcar, y por ello quedan fuera de esta captura. Se mencionan como accesos útiles; su omisión no se considera un hueco del tablón municipal.

## Captura real

Ejecución el 6 de diciembre de 2026 mediante `municipio.anuncios_runner.update`; `manifest._output_dir` apuntó a `evidence/`. El lector navegó por HTTP público de solo lectura y guardó las respuestas originales bajo `evidence/villalgordo-sedipualba/`.

- **680 avisos únicos**, con `clase: pendiente`.
- Tablón vigente: 1 página, 13 avisos.
- Archivo `pub=false`: 22 páginas, 657 avisos.
- Página heredada «Anuncios»: 7 documentos.
- «Noticias y Anuncios»: 1 página, 3 entradas y 3 páginas de detalle.
- «Bandos»: 1 página, estado vacío explícito.
- Total: 699 páginas solicitadas (1 + 22 del tablón, 3 listados municipales adicionales, 3 detalles de noticias y 670 detalles del tablón); resultado `truncated: false`, `complete: true`, `clicks: 698`.

La captura del tablón incluye títulos, URL de detalle, código de anuncio, fecha inicial y fecha final cuando la sede las muestra, y enlaces descargables de los documentos. En 670 filas del tablón, todas presentan fecha inicial; 668 presentan fecha final, 668 tienen adjuntos y 319 muestran texto de descripción. Las fechas iniciales documentadas van de **2015-12-17** a **2026-10-26**. El portal no expone en estas páginas campos de categoría original ni procedimiento; no se inventan. Las tres entradas de «Noticias y Anuncios» conservan sus URL, texto disponible y adjuntos; una de ellas documenta `2020-04-08`. Los siete documentos de la página «Anuncios» conservan el nombre visible/enlace y URL, sin fecha exacta acreditada.

Artefactos de evidencia: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y respuestas HTML/PDF-link del tablón y páginas municipales en `evidence/villalgordo-sedipualba/`. La ejecución final reportó `rows: 680`, `truncated: false` y `complete: true`.

## Planeamiento y otros pasos

Se revisaron las páginas municipales de [Normativa Municipal](https://villalgordodeljucar.es/normativa-municipal/), [Anuncios](https://villalgordodeljucar.es/anuncios/) y el mapa del sitio. No se encontró un inventario actual, fiable y específico de instrumentos o expedientes de planeamiento; la página de normativa no publica documentos. Por ello `proyectos.enabled: false` y se explica la cobertura incompleta en el manifest. La presencia de avisos puntuales sobre obras/planeamiento en el tablón no constituye un feed de planeamiento.

`licencias.enabled: false`: no se verificó un registro público de licencias municipales. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villalgordo_del_jucar -v`: cuatro pruebas correctas. Cubren un aviso de empleo no urbanístico, fechas/ID, adjuntos del detalle, la lista heredada y el recorrido de una paginación simulada con deduplicación.
