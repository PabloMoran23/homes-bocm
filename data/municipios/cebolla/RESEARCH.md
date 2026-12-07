# Cebolla (Toledo): fuentes y cobertura

## Fuentes oficiales consultadas

- Tablón vigente de la Sede Electrónica municipal (Gestiona): https://ayuntamientodecebolla.sedelectronica.es/board/ . Se usa el lector compartido `municipio.gestiona_board`; el tablón expuso una primera página y una página adicional mediante «Mostrar más».
- Archivo municipal «Anuncios»: https://www.ayuntamientodecebolla.com/actualidad/anuncios/ . El sitio municipal sirve siete páginas de archivo y enlaza las publicaciones del archivo. Se visitan las páginas de detalle para guardar sus descripciones y enlaces a documentos.
- Web municipal: https://www.ayuntamientodecebolla.com/ . El archivo aparece enlazado desde la portada en «Avisos anuncios».

El BOP de Toledo es un boletín provincial general, no un archivo municipal dedicado, por lo que queda fuera de esta captura. No se halló un feed municipal fiable de planeamiento; la página de anuncios no constituye un inventario oficial de expedientes de planeamiento. Por eso `proyectos.enabled` permanece en `false`. Licencias y agenda también están desactivadas según alcance.

## Captura de anuncios

Lectura local en `2026-12-05` mediante `municipio.anuncios_runner.update`, con `_output_dir` apuntando a `evidence/`:

- Estado: `ok`, completa; 122 registros y `truncated=false`.
- Gestiona: 12 anuncios vigentes; se visitaron 2 páginas de tablón. Hay título, URL de previsualización, categoría y procedimiento en las filas; las 12 contienen fecha explícita (rango `2026-01-21` a `2026-12-02`). Se conservaron las categorías originales `Anuncios` y `Ayudas y Subvenciones`, y procedimientos como `Pagos`, `Relaciones de Cobros e Ingresos`, `Subvenciones Solicitadas a Otra Administración` y `Cesiones de Bienes`.
- Archivo web municipal: siete páginas de listado; se recorrieron los detalles accesibles. Se capturaron categoría, descripción, fecha publicada, enlace de publicación y enlaces a documentos cuando se ofrecen. Las categorías publicadas incluyen `Anuncios` (67), `Perfil del contratante` (25), `Empleo y cursos de formación` (22), `Ayudas y Subvenciones` (5) y `Noticias` (3). Las 122 filas de la captura tienen fecha documentada; el rango combinado es `2021-02-04` a `2026-12-02`.
- Resultado deduplicado: 122 filas (110 con origen `web_municipal`, 12 con origen `gestiona`); 244 enlaces a documentos quedaron asociados en la captura. El estado del runner informa 129 solicitudes de continuación/clic además de las páginas iniciales; no se detectaron fallos ni límites en la lectura.
- Todos los registros nuevos quedan como `pendiente` para clasificación posterior. La captura une ambos orígenes, deduplica por título y fecha cuando coinciden y conserva el origen de cada fila en `fuente_original`.

Evidencia guardada en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/cebolla-board.html` y `evidence/cebolla-web-archive-response.html`. Las solicitudes se hicieron en modo público de solo lectura con `User-Agent: homes-municipio-anuncios/1.0`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cebolla` ejecuta dos pruebas: conserva un aviso no urbanístico y sigue la paginación del tablón sin duplicar registros. La captura real produjo anuncios y quedó completa.
