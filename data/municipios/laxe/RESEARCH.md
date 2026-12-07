# Laxe — INE 15040

## Fuentes oficiales y cobertura

- [Tablón municipal en castellano](https://sede.laxe.es/sxc/es/informacion/tablon/index.html) — sede electrónica oficial del Concello, alojada en la plataforma de administración electrónica de la Diputación de A Coruña. El tablón indica que presenta los 100 anuncios más recientes y ofrece páginas numeradas y un buscador por texto y fechas.
- [Taboleiro municipal en galego](https://sede.laxe.es/sxc/gl/informacion/tablon/index.html) — versión lingüística del mismo tablón; no se captura por separado para evitar duplicados.
- Cada aviso enlaza a una [página oficial de detalle](https://sede.laxe.es/sxc/es/informacion/tablon/2026/ANUNCIO_PROG_20261117090028003.html), con departamento, fecha, título, expediente cuando consta y documentos PDF. El lector conserva los enlaces de aviso y adjuntos.
- El [Portal Cidadán de Laxe](https://www.concellodelaxe.com/portalcidadan/listado_noticias.php?id_language=1&id_seccionweb=112) responde públicamente, pero esa sección es un tablero dentro del área de Mocidade y no expone anuncios administrativos municipales; no es una fuente equivalente al tablón oficial.
- El BOP de A Coruña y el perfil del contratante son fuentes provinciales o de contratación separadas, no espejos dedicados del tablón municipal. No se incluyen en esta captura.

## Captura y límites

Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Resultado: 96 anuncios, 10 páginas de listado recorridas y 96 páginas de detalle consultadas (106 solicitudes HTTP en total); 96/96 registros tienen fecha de publicación, 96/96 tienen departamento/categoría, 96/96 incluyen expediente y 96/96 contienen al menos un enlace de documento. Fechas publicadas: 2025-06-10 a 2026-11-17. Todos quedan con `clase: pendiente`.

La captura queda `truncated: true`: el tablón describe la lista como los 100 anuncios más recientes y ofrece búsqueda por texto/fechas para encontrar anuncios anteriores, pero no ofrece un índice histórico enumerable. La consulta del formulario con rango de fechas (2020-01-01 a 2026-12-31) devolvió la vista ordinaria de diez páginas, por lo que no se consideró prueba de cobertura histórica. El estado conserva lo recuperado y no declara completo el archivo. No se detectaron fallos en las páginas actuales.

## Planeamiento y configuración

No se verificó un feed municipal fiable y estructurado de proyectos o planeamiento; la página de urbanismo no ofrece un inventario accesible y completo. Por eso `proyectos.enabled: false`. `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` permanecen en `false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_laxe`: 2 pruebas correctas (aviso de empleo no urbanístico y paginación).
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; `anuncios_runner.update` devolvió `status: ok`, 96 filas y `truncated: true`.
