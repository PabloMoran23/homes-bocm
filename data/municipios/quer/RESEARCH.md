# Quer: investigación de anuncios y planeamiento

## Fuentes oficiales consultadas

- Tablón municipal oficial, sede electrónica Gestiona: https://quer.sedelectronica.es/board/
- Inicio de la sede, que enlaza el tablón y muestra una selección reciente: https://quer.sedelectronica.es/info.0
- Web del Ayuntamiento: https://www.ayuntamientodequer.es/
- Boletín Oficial de la Provincia de Guadalajara (referencia general, no incluido como feed municipal): https://boletin.dguadalajara.es/
- Perfil de contratante enlazado desde la sede (servicio general de contratación, fuera de este tablón): https://contrataciondelestado.es/

La sede identifica expresamente «Tablón de anuncios». El listado `/board/` expone los anuncios en exposición, campos de documento, expediente, procedimiento, categoría, descripción y fecha, un buscador/filtro de tipo, y el botón «Mostrar más». No ofrece un archivo o listado histórico separado visible desde la página consultada. Se recorrió la lista completa actualmente expuesta mediante la petición AJAX del botón; no se aplicó ningún filtro por materia, categoría o fecha. La portada `info.0` es una selección de los mismos avisos, no un listado adicional.

El BOP publica avisos y disposiciones generales de Quer y sirve como referencia útil, pero no se incorporó: es el boletín provincial general, no un espejo municipal dedicado ni un archivo de ediciones municipales. El perfil de contratante conduce a un servicio independiente y tampoco forma parte de este tablón. Estas dos fuentes no se consideran feeds municipales omitidos.

## Captura de anuncios

La configuración usa el lector Gestiona compartido con `anuncios.enabled: true` y `anuncios.board_url: https://quer.sedelectronica.es/board/`. La clase configurada en `portal.adapter` es `municipio.adapters.quer:QuerAyuntamientoAdapter`. El certificado TLS de la sede no se valida con el almacén local del entorno; la lectura pública funcionó con `insecure_ssl: true`, sin iniciar sesión ni efectuar escrituras.

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`:

- Resultado: `status=ok`, 16 avisos, 1 petición «Mostrar más», `truncated=false`, estado `complete=true`.
- Páginas: una respuesta HTML inicial y una respuesta AJAX adicional; no hubo fallos ni ciclos.
- Fechas de publicación proporcionadas por la sede: 16/16, entre 2024-03-15 y 2026-12-03. Se conservaron en formato ISO.
- Campos disponibles en los 16 registros: título, expediente, procedimiento, categoría, descripción, fecha de publicación y URL de previsualización del documento. Los registros capturados tienen expediente, procedimiento, categoría y descripción; no se muestra fecha de fin en las filas. Los enlaces de documento son las páginas oficiales de previsualización; el listado no aporta enlaces directos a adjuntos separados.
- Categorías originales: `Anuncios` (15) y `Empleo Público` (1). Se conserva la categoría y procedimiento originales; la captura queda marcada `clase: pendiente` por el pipeline.
- Incluye materias distintas, por ejemplo convocatoria de Junta de Gobierno, ordenanzas fiscales, delegación de competencia, convenios, presupuesto, procesos selectivos, padrón fiscal y programa de colonias felinas. No hay filtros temáticos.
- Evidencia local: `evidence/anuncios.jsonl` (16 registros) y `evidence/anuncios_state.json` (lectura completa, 1 clic).

La sede no expone en este listado histórico público separado; la cobertura corresponde a todos los registros disponibles en el tablón público en el momento de la captura. No se hallaron gaps de página en la lectura. No se afirma cobertura del BOP general ni del servicio independiente de contratación.

## Proyectos, licencias y otras salidas

No se verificó un feed oficial estable que enumere expedientes de planeamiento/proyectos municipales. La sede tiene trámites urbanísticos y un portal de transparencia, pero los formularios o apartados generales no acreditan un inventario consultable de proyectos con registros verificables; por ello `proyectos.enabled: false`. Licencias quedan desactivadas (`licencias.enabled: false`), al no localizarse un registro público fiable de licencias concedidas. No se configura agenda (`schedule.enabled: false`) ni jitter para coordenadas inexistentes (`geocode.jitter_missing: false`). No se inventan registros, fechas ni coordenadas.

## Verificación local

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_quer` ejecutó cuatro pruebas correctamente. Cubren la configuración del adaptador, un aviso ajeno a urbanismo, conversión de fecha y preservación de procedimiento/URL, y la lectura de dos páginas mediante la paginación del lector Gestiona compartido.
