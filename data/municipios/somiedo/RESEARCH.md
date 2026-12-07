# Somiedo: fuentes y captura

## Tablones oficiales consultados

- Tablón vigente de la [sede electrónica municipal](https://somiedo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx). El portal identifica esta dirección como la sede actual y expone anuncios publicados. Se leyó la lista completa, sus fichas y los adjuntos públicos.
- Archivo oficial de la [sede anterior](https://somiedo.sede.e-ayuntamiento.es/informacionpublica/infopublica.action), enlazado desde la sede actual como acceso al tablón anterior al 04/06/2026. La respuesta contiene todos los registros de sus tablas; la paginación de DataTables se realiza en el navegador sobre las filas ya incluidas en esa página, sin una segunda página de servidor.
- Apartado oficial de [edictos del archivo anterior](https://somiedo.sede.e-ayuntamiento.es/informacionpublica/infopublica.action?edictos=1). La respuesta confirmó expresamente «No se ha encontrado ninguna publicación para la búsqueda»; por ello se considera una lista vacía confirmada.

El portal municipal enlaza el tablón vigente, el tablón anterior al cambio de sede y el perfil del contratante. La sede anterior también ofrece grupos de publicaciones de Ayuntamiento de Somiedo, Principado de Asturias, Administración del Estado, juzgados y otras administraciones. Se conservaron todos los grupos expuestos, sin filtrar por tema, fecha ni categoría. El tablón vigente se lee con «Todas las áreas». Los detalles públicos se abren para conservar adjuntos y metadatos. Los IDs usan el ID de documento dentro de un prefijo de fuente estable.

## Captura de verificación

Ejecución con `municipio.anuncios_runner.update` el 2026-12-07, escribiendo en `evidence/` mediante `manifest._output_dir`:

- Resultado: `status=ok`, 60 avisos, `truncated=false`, estado completo.
- Páginas únicas visitadas: 63 (una lista del tablón vigente, una lista del archivo, una lista de edictos vacía confirmada y 60 fichas de avisos). La lista histórica incluyó las 58 filas presentes en la respuesta; la lista vigente incluyó 2 filas.
- Composición histórica: 47 del grupo Ayuntamiento de Somiedo, 6 de Otras administraciones, 3 del Principado de Asturias, 1 de Administración del Estado y 1 de Juzgados, Tribunales, Registros y Notarías.
- Fechas de publicación documentadas: 60/60, entre `2015-02-18` y `2026-12-02`. Fechas de fin de exposición: 3/60. Fechas de publicación en boletín, tal como figuran en las fichas: 10/60.
- Se conservaron 106 enlaces de adjuntos en 60/60 avisos. Una ficha histórica expuso contenido/descripción. No se expusieron campos de procedimiento. El grupo administrativo del archivo se conserva en `categoria`; no se infiere categoría temática.
- Avisos actuales observados: «EXPOSICION PUBLICA LISTADO DE ADMITIDOS BOLSA AYUDA A DOMICILIO», publicado `2026-12-02`, fin `2026-12-09`; «BANDO PLAN DE EMPLEO 26/27», publicado `2026-11-26`, fin `2026-12-11`.
- Cada aviso quedó como `clase: pendiente` para clasificación posterior. IDs únicos comprobados en la salida. No hubo errores ni páginas truncadas.

Los datos están en [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl) y el estado en [evidence/anuncios_state.json](../../../evidence/anuncios_state.json). No se detectaron bloqueos ni fuentes del tablón inaccesibles.

## Planeamiento y otras fuentes útiles

La página municipal de [normativa urbanística](https://www.somiedo.es/normativa-urbanistica1) publica las normas urbanísticas vigentes y enlaza sus documentos. La página municipal de [información urbanística](https://www.somiedo.es/normativa-urbanistica) remite al [Registro de Planeamiento y Gestión Urbanística de Asturias](https://www28.asturias.es/rpgur/action/publico/welcome). Son referencias al planeamiento vigente, pero no se verificó un inventario municipal vivo de proyectos urbanísticos en tramitación; por eso `proyectos.enabled` permanece en `false`. Las convocatorias de información pública urbanística sí se recogen cuando aparecen en los tablones anteriores.

El [BOPA](https://miprincipado.asturias.es/ast/bopa/disposiciones?_pa_sede_bopa_web_portlet_SedeBopaDispositionWeb_mvcRenderCommandName=%2Fdisposition%2Fdetail&p_p_id=pa_sede_bopa_web_portlet_SedeBopaDispositionWeb&p_p_lifecycle=0&p_r_p_dispositionDate=04%2F06%2F2026&p_r_p_dispositionReference=2026-04515&p_r_p_dispositionText=2026-04515) y el [perfil del contratante en la Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) son fuentes oficiales útiles, pero son servicios generales separados, no espejos dedicados del tablón municipal; no se incorporan a esta captura.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_somiedo` pasa 3 pruebas: fechas y anuncio de empleo no urbanístico, preservación de los grupos de origen y seguimiento de una lista con varias páginas. No hay fechas ni coordenadas inferidas.
