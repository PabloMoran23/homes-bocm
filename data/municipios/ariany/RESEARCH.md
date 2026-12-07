# Ariany: fuentes y captura municipal

## Fuentes oficiales consultadas

- [Tauler d'anuncis de la Seu Electrònica (Gestiona)](https://ajariany.sedelectronica.es/board/): listado municipal oficial con columnas Documento, Expediente, Procedimiento, Categoría, Descripción y Fecha de publicación. La lectura en vivo del 6 de diciembre de 2026 fue aceptada por el lector Gestiona y devolvió cero filas; el sitio confirma que no hay elementos en exposición. Es una lista vacía verificada, no un fallo de acceso. El adaptador consulta este tablón en cada captura.
- [Archivo municipal Anuncis (catalán)](https://ajariany.net/ca/anuncis): archivo de avisos del Ayuntamiento, con enlaces a páginas de detalle y adjuntos. Se consultó también [la ruta en castellano](https://ajariany.net/es/anuncios), que muestra el archivo traducido, no una colección separada; no se contó dos veces.
- Los detalles enlazados en la captura son [Permís municipal Autotaxi Ariany](https://ajariany.net/ca/anuncis/permis-municipal-autotaxi-ariany) y [Exposició Pública Proyeto BRUT (Fase II i III)](https://ajariany.net/ca/anuncis/exposicio-publica-proyeto-brut-fase-ii-i-iii). Los documentos descargables se conservan como enlaces en `evidence/anuncios.jsonl`.
- La web municipal enlaza [Guia urbana d'Ariany de SITMUN](https://sitmun.idelma.cat/guia_ariany), un visor/cartografía de consulta, pero no se verificó como feed de expedientes municipales publicados. No se halló un inventario municipal fiable de proyectos/planeamiento; por eso `proyectos.enabled: false`. Las licencias también permanecen desactivadas.
- El [BOIB](https://www.caib.es/eboibfront/) es el boletín autonómico general. No se añadió como feed: no es el tablón/archivo municipal dedicado, y no se trató un boletín general como réplica municipal. Tampoco se incorporó el servicio general de contratación.

## Captura y cobertura observada

Captura en vivo mediante `municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`, el 2026-12-06. Resultado: `status=ok`, dos avisos, `truncated=false`, estado completo. Se visitaron cuatro URL oficiales: el tablón Gestiona (vacío, confirmado por el lector), la primera página del archivo web (dos avisos) y los dos detalles enlazados. El archivo no mostró paginación adicional. El lector sigue la paginación si aparece y marca la lectura truncada ante ciclos, límite de 100 páginas o error.

| Aviso | Categoría publicada | Fecha explícita | Metadatos disponibles |
|---|---|---|---|
| Permís municipal Autotaxi Ariany | Anunci | 2026-10-09 | Página oficial de detalle y dos adjuntos con título y URL; sin expediente, procedimiento ni descripción publicados en la página. |
| Exposició Pública Proyeto BRUT (Fase II i III) | Anunci | 2026-03-06 | Página oficial de detalle; descripción “Publicació web 06 03 2026”; adjunto “Ofici”; sin expediente ni procedimiento. |

El archivo oficial expone avisos vigentes/publicados mediante su propia vista. No ofrece en esta vista un archivo histórico paginado diferente; la búsqueda por filtros y el enlace de la sección “Arxiu” del catálogo de trámites de la Seu no presentan una segunda lista pública de avisos. Esta captura recoge todos los elementos visibles en los listados oficiales verificados. Las fechas proceden de “Data de publicació”; no se infirieron fechas desde los nombres de los ficheros.

Los datos capturados quedan `clase: pendiente`, preservando la categoría original. No se aplican filtros temáticos: el permiso de autotaxi se incluye junto con el aviso de exposición pública. No se encontró un procedimiento distinto a “Anunci” en el archivo web; el tablón Gestiona, vacío en esta lectura, expone esos campos cuando hay filas. Las páginas oficiales visibles no ofrecieron expediente, procedimiento, ni más filas históricas paginadas. El BOIB general y la contratación provincial/general quedan fuera del alcance municipal; no se consideran feeds dedicados del tablón de Ariany.

## Evidencia local y validación

- `evidence/anuncios.jsonl`: dos avisos normalizados, sus enlaces oficiales y los adjuntos disponibles.
- `evidence/anuncios_state.json`: estado de la corrida (`complete: true`, `rows: 2`).
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ariany`: dos pruebas aprobadas, incluida una categoría no urbanística y recorrido de dos páginas con unión de la fuente Gestiona.
