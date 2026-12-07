# Casas de Don Pedro — investigación de fuentes

Revisión y captura en vivo: **2026-12-06**.

## Tablón y avisos municipales

La sede municipal enlaza el tablón virtual y la web municipal. El archivo completo accesible del tablón está alojado en la réplica oficial de la Diputación de Badajoz:

- [Archivo del Tablón Virtual, Ayuntamiento de Casas de Don Pedro](https://accede.dip-badajoz.es/portal/tablonVirtual.do?campo=2&ent_id=34&idioma=1&opc_id=175&pes_cod=9&subseccion=TAB_AYU)
- [Inicio de la sede electrónica municipal](https://sede.casasdedonpedro.es/)
- [Tablón Virtual actual de la sede](https://sede.casasdedonpedro.es/portal/noEstatica.do?opc_id=268&pes_cod=-)
- [Copia del Tablón Virtual en Diputación](https://accede.dip-badajoz.es/portal/noEstatica.do?ent_id=34&idioma=1&opc_id=268)
- [Tablón de la web municipal](https://casasdedonpedro.es/tablon.php)
- [Canal Atom municipal del tablón](https://casasdedonpedro.es/atomtablon.php)
- [Sección municipal Anuncios: Ordenanza Recogida de Residuos](https://casasdedonpedro.es/plantilla.php?enlace=residuos2023)

La réplica de Diputación devolvió el listado del archivo sin filtros: **163 expedientes en una página**. Se visitaron las **163 páginas de detalle** y se capturaron **402 documentos**, con unión por ID estable del documento. El recorrido sigue enlaces explícitos de páginas siguientes y marca la lectura como truncada si una página falla, se repite, supera el tope o deja de estar disponible. En esta lectura la página del índice no ofreció una página siguiente, no se alcanzó el tope y las 163 páginas de detalle respondieron correctamente.

La sección **Anuncios** de la web municipal expone dos documentos de la ordenanza de residuos; ambos se incorporan al mismo conjunto. El tablón independiente de esa web respondió «No hay información» y el canal Atom devolvió un feed válido sin entradas. El Tablón Virtual actual de la sede también se comprobó sin filtros y no mostró anuncios vigentes; el archivo histórico sí conserva documentos publicados anteriormente. La URL primaria de sede tuvo un error de validación TLS en la lectura local directa; la réplica oficial de Diputación respondió correctamente y expone el mismo tablón municipal y su archivo.

La captura en vivo se ejecutó mediante `municipio.anuncios_runner.update` con la salida en `evidence/`. Resultado: **404 avisos/documentos**, `complete: true`, `truncated: false`; 402 proceden del archivo de sede y dos de la sección Anuncios municipal. Los 404 IDs son únicos. De los 402 documentos del archivo, todos tienen fecha de publicación documentada. El intervalo observado es **2020-10-29 a 2026-12-04**. Los dos documentos de la web no muestran fecha de publicación en su página fuente, por lo que su fecha queda vacía.

Se conserva el título de cada documento, la categoría de expediente original y su procedimiento, expediente (año/código), fecha de publicación del documento y del expediente, fecha de creación del expediente, estado cuando está disponible, URL del documento, URL del expediente y evidencia electrónica. No se asignaron fechas no documentadas. Entre las categorías recogidas hay procesos selectivos, decretos, bandos, actas, ordenanzas, subvenciones, contratos menores y planeamiento; la captura no filtra por tema, categoría ni fecha. Las nuevas capturas quedan como `pendiente` para clasificación posterior.

Los documentos de la sección municipal Anuncios son:

- [Consulta del Anuncio](https://casasdedonpedro.es/repositorio/20231214125237.pdf)
- [Propuesta de Ordenanza](https://casasdedonpedro.es/repositorio/20231214125258.pdf)

La web municipal también enlaza el [Perfil del Contratante en la Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/wps/portal/licitaciones) y [PLYCA de Diputación de Badajoz](https://licitacion.dip-badajoz.es/licitacion/UltimosExpte.do). Son servicios separados, no tablones municipales, por lo que no forman parte de esta captura. El Boletín Oficial de la Provincia es un boletín general y tampoco se mezcla con el tablón municipal.

## Planeamiento / proyectos

Se verificó la ficha municipal del registro oficial [SITEX — NNSS.M-005, Casas de Don Pedro](https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39027). Identifica como vigente la modificación puntual nº 1/2014 de las Normas Subsidiarias, enumera sus trámites y documenta aprobación definitiva el **2015-06-25** y publicación el **2015-09-14**. La salida normal de proyectos queda habilitada y separada de anuncios; se captura esta ficha con esas fechas expresas y sin geometría, que la fuente no vincula. No se inventan coordenadas.

También constan publicaciones de planeamiento dentro del archivo de anuncios, por ejemplo [modificación nº 8 de las NN.SS. (DOE 236)](https://doe.juntaex.es/otrosFormatos/html.php?anio=2022&doe=2360o&xml=2022082013); se conservan dentro del conjunto de avisos y no se usan como sustituto del registro de planeamiento SITEX.

No se ha verificado un registro público de licencias concedidas. `licencias.enabled` y `schedule.enabled` permanecen desactivados; `geocode.jitter_missing` permanece en falso.

## Verificación

- `python -m unittest municipio.test_casas_de_don_pedro`: 3 pruebas correctas. Incluye un aviso no urbanístico, recorrido de dos páginas con deduplicación y entrada Atom con fecha ISO.
- Captura en vivo: 404 filas; lectura completa; sin páginas fallidas, loops ni límites alcanzados.
- Captura de proyectos SITEX: 1 ficha verificada, separada de la captura de anuncios.
