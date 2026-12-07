# Cabeza del Buey — fuentes y cobertura

## Anuncios

Fuentes oficiales capturadas sin filtros de tema:

- [Tablón electrónico de la sede municipal (Gestiona)](https://cabezadelbuey.sedelectronica.es/board/). Se usa `municipio.gestiona_board.read_board`, que mantiene la sesión y sigue «Mostrar más» hasta el final. En la captura del 2026-12-07 se recibieron 24 avisos; la lectura recorrió el tablón inicial y 3 peticiones AJAX de continuación. Rango de publicación: 2024-03-25 a 2026-12-03. Las 24 filas incluyen título, URL de previsualización, expediente, descripción, procedimiento, categoría y fecha de publicación; no aparece fecha fin. Categorías originales: Anuncios (21), Bandos (1), Empleo Público (1), Ordenanzas y reglamentos (1). Todos quedan como `pendiente` para clasificación posterior.
- [Archivo municipal del Tablón](https://cabezadelbuey.es/tablon.php), servido por la Diputación de Badajoz. El archivo anuncia páginas numeradas y un enlace de última página. Se siguen los enlaces visibles (`?ini=0`, `?ini=10`, `?ini=20` y `?ini=22&pag=3`), además de la página base; las entradas duplicadas entre páginas se deduplican por destino. Las respuestas inspeccionadas mostraron 26 entradas únicas, con fechas 2019-08-01 a 2026-12-03. Hubo respuestas intermitentes redirigidas al error 403 de Diputación; se capturó en la lectura final, pero se conserva `truncated` si cualquier página falla.
- [Canal Atom del Tablón](https://cabezadelbuey.es/atomtablon.php), enlazado desde la página oficial de [información RSS](https://cabezadelbuey.es/rss.php) como «Canal de Tablón de Anuncios». La respuesta inspeccionada contiene 20 avisos y no expone un enlace `next`; se incluyen títulos, URL de cada entrada, ID Atom, fecha codificada en el ID, fecha/hora de actualización y categoría si la fuente la da. El rango visible es 2024-11-28 a 2026-12-03. Sus duplicados con el archivo se fusionan conservando URLs y fuentes.
- [Anuncios en el BOP de Badajoz para Cabeza del Buey](https://cabezadelbuey.es/bop.php), página municipal dedicada y alojada por la Diputación. Se incluyen sus 35 enlaces oficiales `ventana_anuncio.php`, con referencia BOP y fecha de publicación. La página no muestra paginador ni total y su entrada más antigua visible es 2025-12-15; por prudencia, esta fuente se trata como limitada y la captura final tiene `complete: false` (`truncated: true`). El BOP provincial general queda fuera de esta captura. El servicio independiente de perfil/contratación también queda fuera.

Captura integrada mediante `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`: 86 avisos deduplicados, 7 continuaciones/páginas contabilizadas por el lector y 86 fechas de publicación ISO (rango total 2019-08-01 a 2026-12-03). Se preservan 59 expedientes, 24 procedimientos, 24 categorías originales, 24 descripciones y 79 identificadores documentales; ninguno de los registros acredita fecha fin. Las 86 URLs son enlaces públicos absolutos. El estado está incompleto únicamente por el límite visible del archivo BOP dedicado; las filas capturadas se conservan. La evidencia de respuestas y el JSONL/estado quedan en `evidence/`.

En la portada municipal se ven además cinco anuncios recientes, representados por el canal Atom y/o el archivo del Tablón. El enlace «Anuncios BOP» conduce a la página municipal dedicada incluida arriba; no se incorporan las publicaciones generales de todo el BOP. Tampoco se incorporan listas históricas temáticas de empleo, ordenanzas o licitaciones como si fueran un tablón adicional.

## Planeamiento y proyectos

- [Registro Administrativo de Instrumentos de Planeamiento de SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/ripu), Junta de Extremadura. La tabla oficial ofrece 10 entradas que incluyen Cabeza del Buey, una de ellas compartida con municipios de La Serena. Se capturan estado, referencia de registro, figura, fecha de registro y enlace oficial de detalle. Las fechas son de registro, no de publicación; por eso se guardan en `fecha_registro` y no se reutilizan como fecha de proyecto. La captura observada tiene 10 figuras vigentes. No se publica geometría de proyectos en estas fichas; `publication_ready` queda en `false` y coordenadas/geometría en blanco.
- La información oficial identifica las Normas Subsidiarias como instrumento vigente. El registro SITEX constituye un feed fiable de instrumentos, no un registro de obras en ejecución; por eso `proyectos.enabled: true` conserva los expedientes publicados sin inferir ejecución ni ubicación.

## Estado del adaptador

- `codigo_ine: '06023'`, provincia Badajoz, comunidad autónoma Extremadura.
- Licencias y agenda desactivadas; `geocode.jitter_missing: false`.
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabeza_del_buey` (4 pruebas, OK). Incluyen avisos no urbanísticos, varias páginas del tablón/Atom y el archivo BOP.
