# Montagut i Oix: fuentes y captura

Revisión y captura en vivo: 2026-12-07 (Europe/Madrid). Se consultaron las páginas oficiales de la sede, el e-TAULER y el apartado municipal de urbanismo. La captura de anuncios quedó escrita en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` mediante `municipio.anuncios_runner.update`.

## Anuncios

- **e-TAULER de AOC:** [página enlazada por el Ayuntamiento](https://tauler.seu.cat/inici.do?idens=1710960009), entidad `1710960009`. El lector consulta la lista completa en los estados activo e histórico, página a página, y conserva título, descripción, estado y clasificaciones originales. También lee la ficha pública de cada edicto para conservar sus enlaces estables de documento y diligencia. Los enlaces de descarga se guardan como resolutores públicos `/api/documents/{uuid}/info`; no se almacenan las URL S3 firmadas y temporales.
- **Espejo municipal de edictos del BOP de Girona:** [Edictes del Ayuntamiento](https://montagut-oix.cat/seu-electronica/edictes/). Esta página oficial publica los enlaces PDF de avisos del Ayuntamiento en `ssl4.ddgi.cat`. Se capturaron todos los enlaces visibles. La página examinada muestra 10 entradas, sin paginación ni archivo navegable; no se recorrió el BOP provincial general.
- **Página de transparencia de la sede:** [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/montagutioix/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). La página accesible describe la sección y su frecuencia de actualización, pero no expone registros ni enlaces adicionales de edictos. El tablón operativo al que enlaza el sitio municipal es e-TAULER.

### Resultado de lectura

- 5 páginas de listado visitadas: e-TAULER activo, página 1 de 1; e-TAULER histórico, páginas 1–3 de 3; y una página del espejo municipal DDGI.
- 288 fichas de edicto consultadas: 4 activas y 284 históricas. Se capturaron 298 avisos tras sumar las 10 entradas del espejo DDGI. IDs únicos basados en la entidad y el identificador de e-TAULER, o en el número de documento DDGI.
- Estado de `anuncios_state.json`: `complete: true`, `rows: 298`, `clicks: 5`, `truncated: false`.
- e-TAULER documenta fecha de publicación para los 288 registros, entre **2018-08-01** y **2026-10-15**; 259 tienen fecha de retirada. La descripción está presente en los 288. La categoría de materia está en 265 y el tipo/procedimiento original en 280. Se encontraron 321 enlaces a documentos o diligencias.
- El índice DDGI muestra títulos y PDF, pero no fecha de publicación, categoría ni procedimiento. Esos campos quedan vacíos, sin inferirlos del número de boletín.
- La lectura fue pública y de solo lectura. No hubo errores de página ni límites alcanzados. La cobertura del espejo se limita a las 10 entradas que su propia página ofrece; no anuncia un archivo. Los BOP generales y el servicio independiente de contratación no forman parte de esta captura municipal.

## Planeamiento

La página municipal [Urbanisme](https://montagut-oix.cat/urbanisme/) enumera cuatro modificaciones puntuales de las Normes subsidiàries y enlaza el acceso telemático al [Registre de planejament urbanístic de Catalunya](http://ptop.gencat.cat/rpucportal/inici/ca/index.html). Se verificó que el índice municipal presenta cuatro títulos y documentos PDF asociados; el adaptador conserva esos cuatro instrumentos como salida normal de proyectos. El índice no publica geometrías ni fechas explícitas de publicación o aprobación para todos los instrumentos, por lo que no se inventan y `publication_ready` queda en `false`.

Licencias y agenda se mantienen desactivadas. No se verificó un registro público de licencias concedidas ni una agenda municipal oficial adecuada a esta captura.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_montagut_i_oix` — 3 pruebas correctas. Incluye notices no urbanísticos, paginación de archivo, unión del espejo y fechas/clasificaciones, fallo parcial y lectura de los títulos de planeamiento.
