# Santa Cristina d'Aro: fuentes y captura

## Tablones oficiales

La página municipal [Tauler d'anuncis](https://santacristina.cat/tramits/tauler-danuncis/) comunica que, durante el cambio de plataforma, se deben consultar ambos tablones para no perder avisos todavía en exposición.

- Tablón nuevo municipal (Gestiona): <https://santacristina.eadministracio.cat/board>. Se configuró el lector Gestiona compartido, que recorre «Veure'n més» sin filtrar por materia. Captura en vivo: 18 avisos; 2 páginas/respuestas visitadas (página inicial y una respuesta AJAX); categorías, procedimiento, descripción, expediente, título, URL del documento y fecha de publicación presentes en las filas. Fechas documentadas: 2026-11-20 a 2026-12-03.
- Tablón antiguo de AOC: <https://tauler.seu-e.cat/inici?idEns=1718120002>. Su API pública de listado es <https://tauler.seu-e.cat/api/edictes?ens=1718120002&locale=ca&page=1&size=100>. Se consultaron las páginas 1–5 con tamaño 100, sin filtros. La API anuncia `totalEdictes=490` y `totalPages=5`, pero devolvió 100, 100, 100, 90 y 0 filas respectivamente: 390 avisos únicos. Las 390 filas recuperadas contienen título, descripción, identificador estable, fechas de publicación y retirada, etiquetas y clasificación original (68 categorías distintas; el concepto de clasificación se conserva como procedimiento). Fechas: 2018-10-31 a 2026-12-03. La página 5 vacía y el desfase de 100 registros provocan `truncated=true`; no se infiere que los registros faltantes no existan.

La unión deduplicada de ambas fuentes produjo 408 avisos en la captura local del 2026-12-07. El estado guardado en `evidence/anuncios_state.json` declara `complete: false`; los registros están marcados `clase: pendiente` por el pipeline. Los datos JSONL se preservaron en `evidence/anuncios.jsonl`.

## Alcance y otros feeds

Se incluyen los dos tablones señalados expresamente por el ayuntamiento. El perfil del contratante enlazado desde la web municipal lleva a la plataforma general de contratación, y el BOP de Girona es un boletín provincial general: no se incorporan como tablones municipales dedicados. No se halló un feed municipal fiable y consultable de planeamiento; por eso `proyectos.enabled` permanece desactivado. Licencias y calendario también están desactivados; no se verificó un registro público fiable de licencias concedidas.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santa_cristina_d_aro` pasó (2 tests), incluyendo un aviso de subvenciones ajeno a urbanismo, conversión de fechas y lectura de la página siguiente del tablón Gestiona. La captura se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`: 408 filas, 6 solicitudes/páginas contabilizadas, captura parcial por el desfase de la API histórica.
