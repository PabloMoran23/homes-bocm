# Valdestillas (47182) — investigación de fuentes

## Anuncios oficiales

- Tablón actual: [Sede Electrónica municipal](https://valdestillas.sedelectronica.es/board/). Es una sede Gestiona; se configura el lector compartido sin filtros, con lectura completa del botón «Mostrar más» cuando aparezca.
- El portal municipal de la Diputación enlaza su «Tablón de Edictos» a la misma sede. [Página municipal](https://valdestillas.ayuntamientosdevalladolid.es/el-ayuntamiento/administracion-municipal/tablon-de-edictos). No expone un listado o archivo adicional de edictos en el HTML público inspeccionado.
- La portada de la sede también muestra los avisos recientes, pero no es una fuente separada: enlaza a los mismos documentos del tablón. No se encontró una vista pública de archivo histórico en la sede ni en el portal municipal. El tablero inspeccionado no ofrecía paginador ni enlace a archivo.
- No se añade el BOP de Valladolid general ni el perfil de contratación, que son feeds provinciales/independientes y no un tablero municipal dedicado.

## Planeamiento / proyectos

- Fuente verificada: [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=47&municipio=182), consulta oficial filtrada por provincia 47 y municipio 182. Incluye instrumentos urbanísticos municipales y archivo histórico; el adaptador conserva la categoría (libro e instrumento), fecha de publicación, fecha de acuerdo, título y enlace de documentos si el registro lo ofrece.
- La consulta en vivo mostró 19 registros en 2 páginas, ordenados por fecha de publicación; las publicaciones van de 1997-12-18 a 2026-04-08. La salida conserva `fecha_publicacion` y `fecha_acuerdo`, además del libro, instrumento, título y enlaces a los archivos que el listado expone. No asigna geometría.
- La «Normativa Urbanística» del portal municipal enlaza a esta fuente oficial. No se verificó una fuente municipal adicional de proyectos con cobertura comparable.

## Captura de validación

- Captura en `evidence/` mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando al directorio de evidencia.
- Feed consultado: `https://valdestillas.sedelectronica.es/board/`; páginas visitadas: primera página (sin páginas adicionales ofrecidas); `clicks=0`.
- El tablero expuso 3 avisos, todos preservados: la lista provisional para plaza de administrativo (empleo, no urbanismo), y dos publicaciones del proyecto de normalización AA3 (una referencia BOCYL y un documento del proyecto). La lectura marcó `complete=true`, sin filtros. Fechas de publicación visibles: 2026-12-03 y 2026-11-12 (dos avisos).
- La fuente muestra fecha de publicación, expediente, procedimiento, categoría y descripción; se conservan tal como figuran y las fechas pasan a ISO. Los enlaces de documento se mantienen como URL absoluta de previsualización oficial. No se mostró fecha de fin en los tres registros actuales.
- Cobertura parcial conocida: el sitio no publica un archivo recuperable desde la vista pública actual. La captura representa todos los avisos accesibles en el tablero actual, no un histórico retirado que no está expuesto. El portal municipal refleja el mismo tablero. Sin señales de páginas fallidas o truncamiento en la lectura comprobada.

## Estado de otros servicios

- Licencias desactivadas: no se encontró un registro público fiable de licencias concedidas.
- Agenda desactivada: no se implementa una agenda municipal oficial dentro del alcance.
