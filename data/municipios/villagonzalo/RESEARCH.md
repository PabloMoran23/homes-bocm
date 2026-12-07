# Villagonzalo — INE 06151

## Fuentes oficiales verificadas

- [Tablón electrónico de anuncios](https://ayuntamientodevillagonzalo.sedelectronica.es/board/) — HTTP 200. Portal Gestiona municipal. Incluye anuncios de categorías distintas (por ejemplo, Anuncios, Empleo Público, Órganos de gobierno, Ayudas y Subvenciones y Presupuesto). La lista presenta el control Wicket «Mostrar más»; no se usa `?page=N`.
- [Inicio de la sede electrónica](https://ayuntamientodevillagonzalo.sedelectronica.es/info.0) — HTTP 200. Enlaza el tablón y una sección llamada «Urbanismo y Vivienda». Esta última se presenta con una URL de sesión opaca y la visita no verificó un inventario o feed público fiable de proyectos urbanísticos.
- La web municipal indicada por otras fuentes como `https://www.villagonzalo.es` no se validó como fuente de datos: la conexión HTTPS falló por incompatibilidad de hostname del certificado. No se usó como vía alternativa.

No se localizó un archivo histórico independiente en la sede durante la inspección de la navegación pública. El tablón accesible conserva avisos con fechas de publicación desde 2023, pero no se presume que ofrezca todos los anuncios retirados. No se consulta el BOP general de Badajoz ni la plataforma independiente de contratación: no son espejos municipales dedicados.

## Captura de anuncios

Captura pública en vivo del 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`. El lector Gestiona compartido solicitó la primera página y siguió una respuesta Wicket de «Mostrar más»: 2 páginas visitadas (1 clic), 18 anuncios únicos, `truncated=false` y `complete=true`. Los archivos locales resultantes son `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Categorías originales conservadas: Empleo Público (9), Anuncios (5), Órganos de gobierno (2), Ayudas y Subvenciones (1) y Presupuesto (1). Hay una fecha de publicación documentada para cada anuncio; el rango va de 2023-06-30 a 2026-12-04. La fuente no expuso fecha de fin para ninguno. Se conservan, cuando estaban en las celdas del tablón, título, expediente, procedimiento, descripción, categoría y URL absoluta al documento de vista previa. Los IDs se basan en sede y UUID del documento. Los nuevos registros quedan como `pendiente` para clasificación posterior.

Ejemplos de cobertura no urbanística incluidos: [Anuncio de la convocatoria](https://ayuntamientodevillagonzalo.sedelectronica.es/preview-document/9931f0c0-7f43-45cc-885e-d5b06afb7db6), categoría Anuncios, publicación 2026-12-04; y [bases de selección para cocinero del Centro de Día](https://ayuntamientodevillagonzalo.sedelectronica.es/preview-document/0d9cd667-6dd2-45e6-b396-61b4f29aebd2), categoría Empleo Público, publicación 2026-12-04.

La captura incluye todas las filas que mostró la lista vigente en ambas páginas. La lectura no identificó un archivo separado de avisos ya retirados; por ello, `complete` describe la lista accesible actual y no acredita un histórico integral.

## Cobertura de proyectos y licencias

`proyectos.enabled=false`: la sede anuncia «Urbanismo y Vivienda», pero no se comprobó una fuente pública estable de expedientes de planeamiento/proyectos ni una fuente que aportara fechas o geometría verificables. No se sintetizan proyectos a partir de anuncios. `licencias.enabled=false`: no se verificó un registro público de licencias concedidas. `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villagonzalo`: 2 tests pasaron.
- Captura en vivo: `status=ok`, 18 filas, 1 clic de paginación, no truncada.
