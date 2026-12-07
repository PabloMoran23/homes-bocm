# Barcarrota — INE 06016

Verificación en vivo y captura: 5 de diciembre de 2026. Se usaron solicitudes GET públicas; no se enviaron datos ni se modificaron los sitios.

## Fuentes de anuncios

- [Tablón de la Sede Electrónica](https://barcarrota.sedelectronica.es/board/): sede Gestiona, HTTP 200. Se recorrió con el lector compartido, incluida la paginación AJAX de la sesión: 73 avisos únicos, 7 cargas posteriores a la página inicial, sin repetición ni límite. Los registros conservan título, fecha, expediente, procedimiento, categoría, descripción y URL del documento cuando la sede los publica.
- [Tablón de anuncios municipal](https://barcarrota.es/tablon.php): archivo del Ayuntamiento con 13 páginas numeradas, un enlace adicional a la última página y variantes solapadas de los enlaces. Se visitaron 17 URLs únicas expuestas: la página base; `?ini=0,10,20,30,40,50,60,70,80,90,100,110,120`; `?ini=118`; `?ini=118&pag=13`; y `?ini=120&pag=13`. Las fichas de cada aviso enlazan documentos municipales. La navegación “Siguientes” produce offsets que avanzan indefinidamente incluso cuando las páginas están vacías, así que el lector sigue el mapa finito de páginas numeradas y el enlace “Última”. Una comprobación independiente con GET directo encontró 124 IDs únicos en las páginas expuestas; todos coinciden con la captura, sin IDs ausentes ni adicionales y sin fallos HTTP.
- [Anuncios en el BOP del Ayuntamiento](https://barcarrota.es/bop.php): índice municipal dedicado, HTTP 200, con 34 registros y sin paginación expuesta. Las fichas enlazan al [BOP oficial de la Diputación de Badajoz](https://www.dip-badajoz.es/bop/); se solicitaron las 34 fichas oficiales individualizadas, todas HTTP 200. Se conservaron título, número de anuncio/expediente, fecha, contenido y enlace oficial. Un cotejo directo de los IDs `id_anuncio` del índice confirmó 34/34 coincidencias.

El listado municipal del BOP es una publicación/mirror dedicado a Barcarrota y se incluye. No se captura el índice general del BOP ni el perfil o plataforma general de contratación, que son feeds provinciales/independientes. El tablón principal ya incluye avisos de empleo, normas, subvenciones, contratos, planeamiento y otros asuntos sin filtro temático.

## Resultado y evidencia

La captura combinada contiene **231 avisos**: 73 Gestiona, 124 del archivo municipal y 34 del índice municipal del BOP. Las tres fuentes usan prefijos de ID distintos y la unión no tiene IDs repetidos. Un replay en vivo independiente del lector Gestiona devolvió los mismos 73 IDs (7 cargas posteriores a la página inicial, `truncated=false`). El estado de la captura es `complete=true`, `truncated=false`: se cargó la página inicial Gestiona y se completaron 7 solicitudes AJAX; se visitaron 17 URLs del archivo y una página índice BOP. El campo `clicks=25` del estado suma esas 7 cargas, las 17 URLs de archivo y la página del índice BOP. Además se leyeron 124 fichas del archivo y 34 fichas BOP.

Fechas documentadas en la captura: Gestiona, 2025-10-23 a 2026-12-05 (73/73); archivo municipal, 2023-08-21 a 2026-04-30 (124/124); BOP municipal, 2026-01-05 a 2026-12-04 (34/34). El archivo municipal aporta descripción en 118 avisos y 142 adjuntos en 118 fichas. Las fichas BOP aportan contenido en los 34 avisos; no se encontraron enlaces a adjuntos separados en esas fichas. La evidencia JSONL conserva URLs absolutas de fuente y documento.

La captura y el cotejo están en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/validation.json`. La validación independiente compara los IDs extraídos directamente del HTML público de las páginas del archivo y del índice BOP con los IDs guardados; no depende del mock de red de las pruebas.

## Planeamiento y otros registros

No se verificó un feed municipal completo y procesable de actuaciones urbanísticas, por lo que `proyectos.enabled` permanece desactivado. [SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/imprimirinfogeneral/35175#page=1) es una referencia oficial de figuras de planeamiento de Barcarrota, pero no se validó como inventario completo de actuaciones para el output ordinario de proyectos. No se inventan fases, fechas de proyecto ni coordenadas. Tampoco se verificó un registro público completo de licencias concedidas (`licencias.enabled: false`). La programación automática queda desactivada y `geocode.jitter_missing` es false.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_barcarrota -v`: 4 pruebas correctas. Cubren avisos no urbanísticos, fecha y URL, paginación con enlace a última página y un registro del BOP municipal.
