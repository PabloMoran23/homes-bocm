# Campoo de Enmedio

## Anuncios oficiales

La captura combina dos fuentes públicas oficiales que publican avisos municipales:

- [Tablón de anuncios de la sede electrónica](https://campoodeenmedio.sedelectronica.es/board/), en Gestiona. Se leyó con `municipio.gestiona_board.read_board`; la respuesta verificada expuso 9 anuncios y no mostró control de paginación.
- [Bandos del Ayuntamiento](https://www.campoodeenmedio.org/notice/). Es un archivo municipal separado, con dos páginas enlazadas (`/notice/` y `/notice/index.php?p=2`): 10 entradas en la primera y 3 en la segunda. Se consultó también la página de detalle de cada una de las 13 entradas para conservar fechas, texto y adjuntos.

La captura local del 7 de diciembre de 2026 produjo 21 avisos únicos: 9 de la sede y 13 del archivo municipal, con un anuncio coincidente deduplicado por título; estado `complete: true`, sin páginas fallidas ni truncamiento. Se visitaron 1 URL del tablón, 2 páginas de índice y 13 páginas de detalle. Los HTML recibidos se guardaron bajo `evidence/campoo-de-enmedio/pages/`; el resultado procesado está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Los 21 registros conservan una fecha de publicación documentada (rango `2017-11-29`–`2026-11-19`), categoría original cuando estaba disponible (14 `Bandos`, 4 `Empleo Público`, 3 `Anuncios`), procedimiento en 9 registros y 24 enlaces a adjuntos. Ninguna fuente mostró fecha final de exposición. Los registros nuevos permanecen como `pendiente` para clasificación posterior.

Tres fichas antiguas del archivo municipal enlazan publicaciones concretas del [Boletín Oficial de Cantabria](https://boc.cantabria.es/); esos enlaces se conservan en los registros. No se captura el BOC general como fuente municipal independiente. El [Perfil del contratante municipal](https://www.campoodeenmedio.org/perfilcontratante/) es una vía útil para consultar licitaciones, pero su servicio de contratación es independiente del tablón municipal y queda fuera de esta captura.

## Planeamiento

El listado municipal de [Urbanismo](https://www.campoodeenmedio.org/urbanismo/) expone el bloque `PLANEAMIENTO` y una publicación de aprobación inicial de modificación puntual. El detalle de planeamiento enlaza el PGOU de 2019 y el Plan Parcial SEC SUR 8 Matamorosa de 2021. Se capturaron esos tres registros en `evidence/proyectos.jsonl`; no se asignó fecha ISO a partir de los años incluidos en sus títulos.

La fuente no aporta geometrías ni coordenadas verificadas para los expedientes, por lo que `publication_ready` es falso y las geometrías permanecen vacías. No se verificó un registro público municipal de licencias concedidas; licencias y calendario quedan desactivados. `geocode.jitter_missing` permanece en falso.

## Verificación

- `python -m unittest municipio.test_campoo_de_enmedio`: 3 pruebas correctas. Cubren un aviso no urbanístico, paginación de dos páginas, deduplicación entre fuentes, fecha y adjunto.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: `status=ok`, 21 filas, `truncated=false`.
- Lectura en vivo del feed municipal de planeamiento: 3 registros.

No se observaron páginas fallidas ni cobertura parcial en las fuentes oficiales consultadas.
