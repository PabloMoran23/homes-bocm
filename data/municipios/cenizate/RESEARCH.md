# Cenizate: fuentes y cobertura

## Tablones y archivos oficiales

- [Tablón electrónico de la sede municipal (Sedipualba)](https://cenizate.sedipualba.es/tablondeanuncios/default.aspx): lista pública vigente; la respuesta verificada muestra 5 anuncios y enlaza las fichas y documentos de cada aviso.
- [Archivo de anuncios de la sede](https://cenizate.sedipualba.es/tablondeanuncios/default.aspx?pub=false): vista histórica distinta de la lista vigente. En la lectura del 2026-12-06 devolvió 30 registros (desde 2025-12-15 hasta 2026-11-09); la respuesta no mostró control de página siguiente. Como el número observado llega a 30 y no hay forma pública expuesta de comprobar si hay más, el adaptador conserva esos avisos y marca la captura como truncada.
- [Archivo municipal de anuncios](https://cenizate.es/anuncios/): índice del Ayuntamiento con 10 avisos históricos, del 2019-02-20 al 2023-07-03. No mostró más página. Sus avisos se unen por URL con el tablón, sin duplicados.
- [RSS del tablón](https://cenizate.sedipualba.es/tablondeanuncios/tablon_rss.aspx): accesible y consistente con los cinco anuncios vigentes de la lista; no contiene los registros históricos del archivo.

La captura ejecutada con `municipio.anuncios_runner.update` escribió en `evidence/`: 45 anuncios únicos (5 vigentes, 30 del archivo Sedipualba y 10 del archivo municipal), `complete: false` por el límite observado de 30 entradas del archivo histórico. Se consultaron las tres páginas de índice y 45 fichas de aviso (35 Sedipualba y 10 páginas municipales), además del RSS. La respuesta del tablón vigente daba fechas de publicación y fin; las páginas históricas dieron fechas de publicación y fin; el índice del municipio dio fecha de publicación. En el conjunto hay 45 fechas de publicación (2019-02-20 a 2026-11-30), 35 fechas de fin, descripciones de ficha y 76 enlaces de adjuntos. Las fichas de Sedipualba no exponen campos separados de categoría, procedimiento o expediente en el HTML público consultado; se preservan títulos, identificadores oficiales, fechas, contenido y adjuntos tal como se publican. No se filtró por temática.

La página de sede enlaza también el [perfil del contratante en la Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/), que es un servicio separado y no un tablón municipal. El [BOP de Albacete](https://www.dipualba.es/bop/) es el boletín provincial general, no un espejo dedicado al municipio; ambos quedan fuera de esta captura.

La captura en vivo produjo anuncios y los tests pasan. La cobertura de avisos queda parcial por el límite del archivo histórico, no por una lista vacía o inaccesible. Las respuestas descargadas y la captura JSONL quedan en el directorio `evidence/` de este lote.

## Planeamiento

El portal oficial de [Planeamiento y Urbanismo de Castilla-La Mancha](https://urbanismo.castillalamancha.es/planeamiento) ofrece información e instrumentos municipales. Se verificaron documentos de Cenizate publicados por la Junta:

- [Plan de Delimitación de Suelo Urbano, acuerdo de 2010-03-16](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/CPUAB2010_03_16.pdf).
- [Modificación nº 4 del Plan de Delimitación, acuerdo de 2023-09-28](https://urbanismo.castillalamancha.es/sites/default/files/expedientes/cpotu_albacete_modificacion_no_4_pdsu_de_cenizate.pdf).

El adaptador deja estos documentos en `proyectos.jsonl` como inventario oficial de planeamiento; no asigna coordenadas ni geometría. No se encontró una descarga municipal abierta con geometría verificable. Licencias y calendario quedan desactivados, y no se aplica jitter a ubicaciones ausentes.
