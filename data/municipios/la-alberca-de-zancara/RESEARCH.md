# La Alberca de Záncara — INE 16007

Verificado el 6 de diciembre de 2026 con lecturas públicas de solo lectura.
La captura produjo 2.020 anuncios únicos y terminó con `complete: true`.

## Fuentes de anuncios

- [Tablón de la sede electrónica (Gestiona)](https://albercadezancara.sedelectronica.es/board/): HTTP 200. El lector compartido Gestiona recorrió la lista vigente; la respuesta confirmó 6 avisos y no expuso botón «Más publicaciones» en el tablón. Los 6 conservan ID de documento, título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha publicada. Fechas explícitas: 2025-01-27 a 2026-11-12. Hay 4 categorías originales: Empleo Público (3), Órganos de gobierno (1), Ordenanzas y reglamentos (1) y Anuncios (1).
- [Archivo municipal «La Alberca de Záncara Informa» de BandoMóvil](https://www.bandomovil.com/web_widget.php?municipio=laalbercadezancara): feed público dedicado con paginación y archivo. Se visitaron las 80 páginas (79 avances) y las 1.996 fichas de aviso enlazadas; no se filtró por categoría, fecha ni asunto. Fechas publicadas: 2016-02-10 a 2026-12-01; 13 categorías originales, incluidas Info General, Defunciones, Cultura, Empleo, Urbanismo, Sanidad, Medio Ambiente y Economía. Hay fecha y categoría en las 1.996 fichas; 1.994 tienen descripción en la ficha de listado. Las 1.996 páginas de detalle se leyeron correctamente; 1.536 avisos tienen adjuntos y 1.582 tienen enlaces conservados.
- [Web oficial municipal](https://www.albercadezancara.es/) y [archivo paginado](https://www.albercadezancara.es/?start=16): las dos páginas públicas exponen 19 tarjetas de publicaciones. Se conservaron todas, sin seleccionar por título o tema. El listado no muestra categoría y no acredita fecha de publicación para esas tarjetas; se deja la fecha vacía. Se capturaron sus enlaces y adjuntos disponibles. Una tarjeta repetía exactamente la publicación de BandoMóvil «XXII SEMANA CULTURAL. Del 27 de abril al 3 de Mayo de 2016»; se conserva un solo ID estable con las dos URLs oficiales. Las otras 18 tarjetas aportan registros adicionales.
- La ruta del menú municipal titulada «Tablón de Anuncios», [https://www.albercadezancara.es/tablon-de-anuncios](https://www.albercadezancara.es/tablon-de-anuncios), respondió HTTP 404. Como alternativa legítima se leyeron las dos páginas de tarjetas públicas de la web oficial y el archivo dedicado de BandoMóvil, además del tablón vigente de la sede electrónica. No se halló un archivo municipal específico del BOP. El BOP general de Cuenca y el perfil separado de contratación no se mezclan con la captura municipal.

## Resultado y evidencia

La unión contiene 2.020 IDs globalmente únicos: 6 de Gestiona, 1.996 de BandoMóvil y 18 tarjetas adicionales de la web municipal; un espejo exacto entre BandoMóvil y la web municipal se deduplicó sin perder ninguna URL. Todos los avisos nuevos quedan `pendiente` de clasificación por el pipeline compartido. Los anuncios urbanísticos se conservan igual que las demás categorías.

La evidencia local está en `evidence/`: `anuncios.jsonl`, `anuncios_state.json` y respuestas HTML de las 80 páginas BandoMóvil, las dos páginas de la web municipal, el tablón Gestiona, dos detalles BandoMóvil con documentos adjuntos y la respuesta 404 de la ruta municipal antigua. El estado final indica `rows: 2020`, `clicks: 80` y `complete: true`.

## Planeamiento y otros pasos

No se verificó un inventario municipal independiente y fiable de instrumentos o proyectos urbanísticos. Por eso `proyectos.enabled: false`; los anuncios urbanísticos que sí se publiquen en los tablones están incluidos en la captura general. No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_alberca_de_zancara -v`: 4 pruebas pasan. Cubren un anuncio de empleo no urbanístico, el recorrido de archivos paginados, los adjuntos de la web municipal y la deduplicación del espejo conservando ambos enlaces.

Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: estado `ok`, 2.020 filas, 80 páginas adicionales recorridas y ninguna fuente o página incompleta.
