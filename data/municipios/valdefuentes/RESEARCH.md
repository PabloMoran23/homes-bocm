# Valdefuentes: fuentes y cobertura

Revisión y captura en vivo: 2026-12-06. Las páginas HTML originales se conservaron
en `evidence/` durante la captura local.

## Tablón municipal y archivo

- [Tablón público de la sede Gestiona](https://valdefuentes.sedelectronica.es/board/): se leyeron los 11 avisos vigentes en la exposición pública. El lector compartido siguió una petición «Mostrar más» de Wicket y terminó sin truncamiento.
- [Archivo municipal del tablón](https://www.valdefuentes.es/tablon-de-anuncios): la web oficial municipal expone una lista paginada de 22 páginas; se visitaron todas, con 10 registros por página. Se capturaron 220 registros con IDs de contenido distintos, incluidos anuncios de empleo, presupuesto, delegaciones, patrimonio, urbanismo y otros asuntos.
- Unión capturada: 231 registros con 231 IDs distintos. `anuncios_state.json` marca `complete: true`; no hubo páginas fallidas, bucles ni topes alcanzados. Los IDs Gestiona se derivan de la sede y del UUID del documento; los del archivo, del ID de contenido.
- Fecha publicada disponible en los 231 registros: desde 2009-09-23 hasta 2026-11-27. Los 11 registros Gestiona exponen título, fecha, expediente, descripción, categoría y procedimiento originales. Los 220 registros del archivo exponen título y fecha; 134 incluyen enlace a su anuncio PDF específico del BOP de Cáceres. El archivo no expone descripción, expediente, categoría ni procedimiento en su listado.
- La sede también enlaza el [Perfil del contratante](https://valdefuentes.sedelectronica.es/contractor-profile-list). Es un servicio de contratación separado y no forma parte del tablón capturado. El BOP general tampoco se importa como feed municipal; el archivo municipal sí ofrece enlaces puntuales a los anuncios BOP correspondientes.

## Planeamiento

- [Registro de Instrumentos de Planeamiento de SITEX](https://sitex.juntaex.es/SITEX/ptofiguras/ripu): se encontraron seis figuras de Valdefuentes y se consultaron sus seis fichas oficiales en SITEX. Se conservan en `proyectos.jsonl` para la salida normal de proyectos.
- Las fichas publican fechas de aprobación, depósito y publicación cuando constan, además de enlaces DOE y documentos. Fechas de publicación registradas: desde 2005-12-03 hasta 2026-05-06. Cinco figuras constan vigentes y una figura anterior consta no vigente.
- Fuente disponible y verificable, pero sin geometrías en las fichas; los proyectos no se marcan listos para publicación geográfica. La cobertura de proyectos es la del registro oficial de instrumentos, no una colección de geometrías.

## Límites y configuración

- No se identificó un registro público fiable de licencias concedidas: `licencias.enabled: false`.
- No hay feed municipal de calendario verificado: `schedule.enabled: false`.
- `geocode.jitter_missing: false`; no se inventan coordenadas.
- No se observó truncamiento en la lectura del tablón ni una página inaccesible en la captura del 2026-12-06. El archivo comienza el 2009-09-23 según las fechas que publica la lista; no se atribuyen avisos anteriores no expuestos por el archivo.
