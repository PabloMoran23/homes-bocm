# El Pla del Penedès: fuentes y cobertura

## Tablón municipal

- Fuente capturada: e-TAULER de AOC, dedicado a El Pla del Penedès (`idEns=816400000`): https://tauler.seu-e.cat/inici?idEns=816400000
- Réplica/enlace oficial municipal: https://www.elpladelpenedes.cat/ajuntament/transparencia y portal de transparencia https://seu-e.cat/ca/web/elpladelpenedes/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis. Ambos identifican el tablón externo del municipio.
- Se usa el API público de lista del propio e-TAULER: https://tauler.seu-e.cat/api/edictes?ens=816400000. Se consultó sin filtros temáticos, categoría ni fechas y se recogieron registros activos e históricos.
- Captura en `evidence/anuncios.jsonl`; estado reproducible en `evidence/anuncios_state.json`. El 2026-12-06 la API informó 568 anuncios y 3 páginas con tamaño 200. Se visitaron las páginas 0, 1 y 2; 568 registros únicos; `complete: true`, sin páginas fallidas ni límite alcanzado.
- Metadatos de la captura: 568/568 incluyen título, descripción y fecha de publicación documentada; las fechas van de 2018-10-29 a 2026-12-04. 566/568 incluyen fecha de retirada/fin. La clasificación documental original está expuesta en 548 registros y la procedencia/procedimiento en 544. Se mantienen los campos originales cuando existen; los vacíos no se completan por inferencia. El detalle se enlaza con URL absoluta por ID de edicto.
- La captura incluye materias diversas (por ejemplo, padrón fiscal, convocatorias del pleno, elecciones y empleo), sin filtrar por materia. Se conservan también avisos históricos del archivo público.
- No se incluyen el BOP general de Barcelona ni el perfil independiente de contratación como parte del tablón. Son útiles para completar búsquedas documentales por publicación oficial o licitación, pero son fuentes externas distintas y no sustituyen el tablero municipal. Perfil: https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&idCap=1502898

## Planeamiento y otros flujos

- La transparencia municipal enlaza el planeamiento urbanístico con el Registro de Planeamiento Urbanístico de Cataluña (RPUC): https://seu-e.cat/ca/web/elpladelpenedes/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic
- El RPUC es el registro oficial de la Generalitat para consultar los instrumentos vigentes de los municipios catalanes: https://territori.gencat.cat/ca/06_territori_i_urbanisme/urbanisme/registre_de_planejament_urbanistic_de_catalunya_intern/ . Por ello `proyectos.enabled` sigue activo y el adaptador deja una referencia municipal a la consulta del registro, sin inventar fechas ni geometría. La página de consulta es interactiva y el adaptador no extrae un inventario detallado de cada expediente; no debe interpretarse su fila como un nuevo proyecto aprobado.
- No se verificó un registro público municipal de licencias concedidas: `licencias.enabled: false`. `schedule.enabled: false` porque no se encontró un feed municipal fiable de ejecución/programación. `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_el_pla_del_penedes`: 2 pruebas correctas (aviso no urbanístico con metadata original y recorrido de varias páginas).
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: 568 filas, `truncated: false`.
