# Valderas: fuentes municipales

## Tablones y captura de anuncios

La web municipal enlaza el **Tablón de anuncios sede electrónica** a la sede oficial Gestiona. El manifest usa el lector compartido Gestiona para recuperar el tablón vigente completo y combina esos anuncios con el archivo de la web municipal.

- Tablón vigente: https://aytovalderas.sedelectronica.es/board/
- Índice municipal de bandos y anuncios: https://www.aytovalderas.es/ayuntamiento/tablon-de-anuncios/
- Archivo municipal público: https://www.aytovalderas.es/ayuntamiento/tablon-de-anuncios/indexOld.html
- Portal de transparencia enlazado desde la web municipal: https://aytovalderas.sedelectronica.es/transparency
- Perfil del contratante municipal: https://www.aytovalderas.es/perfil-del-contratante/

La captura local del 2026-12-06 recorrió el tablón Gestiona mediante 6 llamadas de «Mostrar más» y leyó dos páginas del archivo municipal, además de las 15 páginas individuales de avisos archivados para recuperar adjuntos. Resultado: 65 avisos vigentes del tablón y 15 avisos archivados; 80 registros en total, sin duplicados por ID, y `truncated=false`. Los avisos del tablón vigente incluyen título, enlace oficial al documento, categoría, procedimiento, descripción y expediente cuando la sede los muestra. 65 de esos registros exponen fecha de publicación, entre 2024-10-18 y 2026-10-30. Los 15 avisos del archivo exponen título y página oficial; la lista no acredita fecha de publicación. Se encontraron adjuntos en 13 páginas archivadas. Las capturas nuevas quedan con `clase: pendiente`.

El archivo de la web municipal es antiguo y sus páginas listan publicaciones archivadas; no se puede afirmar que cubra publicaciones históricas anteriores a los elementos expuestos por el propio archivo. No se encontró un índice de paginación adicional después de la segunda página. El sitio también enlaza el perfil del contratante; se deja como referencia y no se captura como un tablón municipal. El BOP de León y el BOCyL son boletines generales y no se incorporan como fuentes municipales independientes.

## Planeamiento y licencias

No se verificó un inventario o feed municipal fiable de proyectos de planeamiento vigente. El tablón puede contener anuncios de urbanismo, pero no es un registro de proyectos. Por ello `proyectos.enabled=false`. `licencias.enabled=false`; no se encontró un registro público municipal verificable de licencias. No se infieren fechas ni geometrías.

## Evidencia local y validación

La salida local del lector está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Estado de la lectura: 80 filas y `complete=true`. Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_valderas` (3 pruebas correctas), incluyendo un aviso no urbanístico y paginación.
