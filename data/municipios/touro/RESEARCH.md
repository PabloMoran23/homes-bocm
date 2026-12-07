# Touro: fontes municipais

## Tablón oficial

- Fonte principal: [Taboleiro de anuncios da sede electrónica](https://sede.touro.gal/sxc/gl/informacion/tablon/index.html?page=1).
- A sede informa que su vista normal muestra los 100 anuncios más recientes y ofrece un buscador por texto y fechas para localizar otros. Se envió una búsqueda sin texto, desde 01/01/1900 hasta la fecha de captura, para recuperar el archivo sin filtrar por materias. La respuesta de búsqueda incluyó todos sus resultados en una sola página, sin enlaces de paginación.
- Se recorrieron 1 página de resultados y 348 páginas individuales de anuncios. Cada detalle se consultó para conservar los enlaces a los PDF oficiales de anuncio y de documento sellado.
- Captura local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, mediante `municipio.anuncios_runner.update`. Resultado: 348 avisos únicos, estado completo, sin fallos. Fechas de publicación expresas: 2013-10-31 a 2026-11-18; los 348 avisos tienen fecha y descripción. Se conservaron 743 enlaces a adjuntos en 343 avisos. La lista no expone campos separados de categoría, expediente o procedimiento, por eso esos campos quedan vacíos. Títulos y descripciones se mantienen literalmente.
- El listado incluye empleo, contratación, hacienda, normativa y otras materias. Por ejemplo, “ALCALDÍA — Modificación de créditos terceira baixo a modalidade de suplemento de crédito” es una publicación de hacienda, no urbanismo.
- El sitio municipal [Concellodetouro.com](https://www.concellodetouro.com/) también enlaza publicaciones a este tablón. No se halló un segundo archivo oficial municipal independiente. Los PDF descargables desde la sede se alojan en su ruta oficial `/sxc/export/.../downloads/Tablon/`.
- La sede enlaza el [BOP da Coruña](https://bop.dacoruna.gal/) y el perfil del contratante municipal. Son servicios distintos, no tablones o archivos municipales dedicados, y no se incorporaron a esta captura.

## Planeamiento y licencias

La sede ofrece trámites de Urbanismo, pero no se verificó un inventario municipal fiable de instrumentos o expedientes de planeamiento ni un registro público de licencias concedidas. Por ello `proyectos.enabled` y `licencias.enabled` permanecen en `false`; los anuncios de urbanismo que se publiquen en el tablón sí forman parte de la captura general.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_touro` — 3 pruebas correctas. Cubren un anuncio no urbanístico, fechas explícitas, páginas múltiples, deduplicación y restricción de enlaces al dominio oficial.
