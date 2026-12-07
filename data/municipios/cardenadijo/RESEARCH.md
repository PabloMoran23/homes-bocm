# Cardeñadijo: fuentes y captura

## Tablón municipal

- Fuente oficial capturada: [tablón de la sede electrónica](https://cardenadijo.sedelectronica.es/board/).
- La sede identifica el Ayuntamiento de Cardeñadijo y sirve el tablón con esPublico Gestiona. Se configuró el lector compartido en `anuncios.enabled: true` con esa URL.
- Captura en lectura pública el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. El resultado guardado allí incluye `anuncios.jsonl` y `anuncios_state.json`.
- Se visitó la portada del tablón y 12 páginas adicionales mediante las llamadas AJAX «Más» de Gestiona. Resultado: 128 avisos, `complete: true`, sin truncamiento. No se aplicaron filtros por tema, categoría ni fecha. IDs basados en host Gestiona e identidad de documento.
- Fechas explícitas de publicación disponibles en los 128 registros, entre 2013-11-28 y 2026-12-02. La sede no expuso fecha de fin en los registros capturados. Los 128 incluyen título, enlace oficial de vista previa del documento, expediente (cuando consta), categoría original, procedimiento original y descripción; no se inventan los datos ausentes. Los enlaces `preview-document` son las referencias públicas a los documentos de cada aviso.
- Categorías originales: Órganos de gobierno (62), Urbanismo (30), Ordenanzas y reglamentos (28), Anuncios (7) y Presupuesto (1). También se capturaron avisos de empleo, entre otros asuntos, dentro de estas categorías; ninguno se excluyó por materia.
- La portada de la sede presenta un resumen y un botón «Más publicaciones»; se consultó el tablón paginado completo como fuente íntegra. La ruta convencional `/board/archive/` devuelve 404, y `/info.0` redirige en bucle al intentar leerla directamente. No se halló un archivo separado de tablón municipal en los sitios oficiales consultados. La sede enlaza el [Perfil de Contratante](https://contrataciondelestado.es/), servicio de contratación aparte que no forma parte del tablón municipal.

## Planeamiento y proyectos

- La [ficha oficial de Cardeñadijo en la Diputación de Burgos](https://prewww.burgos.es/provincia/municipio/cardenadijo) ofrece un enlace llamado «Archivo de Planeamiento Urbanístico» a `http://www.jcyl.es/plau/lplanes.plau?municipio=09073`.
- Se comprobó el enlace públicamente. Redirige a `https://servicios.jcyl.es/PlanPublica/lplanes.plau?municipio=lplanes.plau`, sin conservar el código municipal; la respuesta recibida no identifica Cardeñadijo ni da registros utilizables. Es una referencia oficial útil para consulta manual, pero no se verificó un feed fiable de proyectos para captura. Por ello `proyectos.enabled: false`; no se fabrican expedientes ni coordenadas.
- La ficha provincial solo enlaza el archivo de planeamiento; no se encontró allí un tablón municipal replicado. La [Central de Contratación de la Diputación](https://central.burgos.es/inicio.do) es una plataforma general de contratación municipal y queda fuera de esta captura.

## Validación

- `python -m unittest municipio.test_cardenadijo`: 2 pruebas correctas. Cubren un aviso de empleo (no urbanístico) y la lectura de dos páginas con unión de registros.
- La captura real terminó con estado `ok`, 128 filas, 12 clics y sin truncamiento.
