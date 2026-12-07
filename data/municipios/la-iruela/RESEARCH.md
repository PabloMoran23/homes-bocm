# La Iruela: fuentes y captura

## Tablón municipal

- Tablón vigente de la Sede Electrónica Gestiona: <https://lairuela.sedelectronica.es/board/>.
- La portada oficial anuncia además «Anterior Tablón de Anuncios» en la sección «ANTERIOR SEDE»: <https://lairuela.sedelectronica.es/info.0>.
- La referencia anterior conduce al dominio histórico `pst.lairuela.es`. En la comprobación pública del 6 de diciembre de 2026 no fue posible leerlo: el certificado HTTPS no coincide con el host y, omitiendo la validación del certificado, la petición termina en un bucle de redirección HTTP 302. El destino no permite verificar si quedan edictos históricos y por eso la captura se marca incompleta. No se halló un espejo oficial alternativo de ese archivo.
- El BOP de Jaén es un boletín provincial general, no un archivo dedicado a La Iruela; no se mezcla con la captura. El servicio independiente de contratación tampoco se usa como feed municipal.

El adaptador usa `municipio.gestiona_board.read_board` para conservar la paginación AJAX del tablón actual y todos sus registros, sin filtros por tema, categoría o fecha. Para cada aviso abre su página pública de previsualización y extrae el enlace PDF expuesto por el iframe, junto con el título del documento. Los errores en páginas de aviso o documentos dejan la lectura truncada.

## Captura verificada

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`:

- Feed del tablón actual: 2 páginas de listado (página inicial y 1 respuesta «Mostrar más»), 18 avisos y 18 enlaces PDF.
- Páginas de detalle/previsualización consultadas: 18. Además se intentó consultar la raíz del archivo histórico `https://pst.lairuela.es/`.
- Estado: 18 filas, 1 clic, `complete: false` / `truncated: true` por el archivo histórico anunciado pero inaccesible. El tablón vigente sí llegó al final de su paginación.
- Los 18 avisos tienen título, expediente, procedimiento, categoría, descripción, fecha de publicación y URL de previsualización. Los 18 incluyen enlace PDF. Ninguno documenta fecha de fin.
- Fechas de publicación observadas: 2025-01-09 a 2026-11-30 (ISO). Categoría original: 17 «Anuncios», 1 «Bandos». Hay procedimientos distintos de empleo y urbanismo, incluidos contratación, subvenciones, padrón, licencias de actividad, medio ambiente y normativa; se conservan todos. Ejemplo no urbanístico: «bando abandono animales».
- IDs de los 18 registros son únicos en la captura. La evidencia JSONL y el estado están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y licencias

El BOJA acredita la publicación oficial del PGOU de La Iruela en 2015: <https://www.juntadeandalucia.es/boja/2015/145/16>. Es una publicación de aprobación del plan, no un feed municipal actualizable ni un inventario vigente de proyectos/expedientes. No se encontró un registro municipal público fiable de planeamiento en actualización continua; por ello `proyectos.enabled` permanece en `false`. Las licencias y el calendario también permanecen desactivados, y `geocode.jitter_missing` es `false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_iruela` pasa 2 pruebas: paginación con dos páginas que incluye un aviso no urbanístico, y preservación de registros con marca de truncamiento cuando falla el archivo anunciado.
