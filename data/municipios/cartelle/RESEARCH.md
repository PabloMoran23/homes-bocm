# Cartelle: fuentes y captura

## Fuentes oficiales de anuncios

- **Taboleiro da sede electrónica de Cartelle:** https://cartelle.sedelectronica.gal/board/ — listado dedicado, accesible sin autenticación. La página inicial de la sede enlaza al mismo tablón: https://cartelle.sedelectronica.gal/info.0.
- **Archivo municipal “Bandos”:** https://www.concellocartelle.es/cc/es/category/bandos/ — sección del sitio municipal, con cuatro páginas de archivo. Se recorrieron las páginas `/page/2/`, `/page/3/` y `/page/4/`, además del detalle oficial de cada entrada.
- **Taboleiro de Cartelle en EidoLocal (Xunta de Galicia):** https://www.eidolocal.gal/guialocal/fichaguia?codigoEELL=32020&tab=4 — apartado específico del perfil municipal, publicado y mantenido por la Xunta. Se capturaron las seis entradas visibles.

Las tres fuentes se combinan sin filtrar por materia. Se conservaron las categorías originales cuando estaban expuestas; la sede también publica expediente, procedimiento, descripción y fecha. Los detalles del archivo municipal aportan la descripción completa y los adjuntos cuando los muestran. EidoLocal aporta categoría, procedimiento y fecha cuando aparecen en el propio registro. Las fechas abreviadas de las tarjetas de “Bandos” no indican año; por eso se dejan vacías. No se infirieron fechas.

## Captura de 2026-12-06

La lectura en vivo se ejecutó con `municipio.anuncios_runner.update` y `manifest._output_dir` establecido en `evidence/`.

- Resultado: `status=ok`, 48 registros únicos por ID, `clicks=3`, `truncated=false`, estado `complete=true`.
- Sede electrónica: 7 anuncios en una página; las fechas ISO disponibles fueron `2025-01-01`, `2025-09-30`, `2026-02-05`, `2026-03-24`, `2026-10-05` y `2026-12-02` (dos filas comparten fecha).
- EidoLocal: 6 anuncios; fechas ISO `2018-05-29`, `2018-06-21`, `2019-05-31`, `2022-05-10`, `2025-07-11` y `2026-03-25`.
- Archivo “Bandos”: 35 anuncios en cuatro páginas (10, 10, 10 y 5); no se publicaba el año de las fechas en las tarjetas. Se visitaron también los 35 detalles para conservar texto y adjuntos disponibles; una entrada no tenía texto de descripción y otra no exponía descripción en el detalle.
- Evidencia HTML de las páginas de listado y de los 35 detalles conservada en `evidence/source-pages/`. El resultado y estado del runner se guardaron en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

El tablón de la sede no expone control de paginación ni un archivo histórico en la página pública observada; se capturaron todas sus siete filas disponibles. EidoLocal tampoco mostró paginación en el apartado municipal observado. El archivo municipal “Bandos” sí muestra cuatro páginas y se recorrieron todas las enlazadas. No hubo errores de acceso, límites ni páginas fallidas en la lectura completa.

## Cobertura y enlaces relacionados

El Boletín Oficial de la Provincia de Ourense, https://bop.depourense.es/, es un boletín provincial general y queda fuera de esta captura municipal. El perfil de contratante https://cartelle.sedelectronica.gal/contractor-profile-list es un servicio de contratación separado; se deja como enlace útil y no se presenta como un tablón municipal omitido.

Para planeamiento se consultó el inventario oficial SIOTUGA: https://siotuga.xunta.gal/siotuga/urb?lang=gl_ES y el inventario municipal https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=32020. La fila actual de Cartelle indica “Plan Básico Autonómico” y “Sin planeamiento general”; no había expedientes municipales de planeamiento que generar como proyectos. EidoLocal mantiene una referencia más antigua a las Normas Subsidiarias Provinciales de Planeamiento con fecha `1991-04-03`, pero no se trató como proyecto municipal, al no estar corroborada por el estado actual de SIOTUGA. Por eso `proyectos.enabled` permanece en `false`; licencias y schedule también están desactivados, y `geocode.jitter_missing` permanece en `false`.
