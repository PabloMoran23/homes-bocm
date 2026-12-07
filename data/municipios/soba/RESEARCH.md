# Soba: fuentes oficiales y cobertura

Revisión y captura en vivo: 2026-12-06. La captura de anuncios se ejecutó con
`municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a
`evidence/`. El resultado fue `status=ok`, `rows=3`, `clicks=0`,
`truncated=false`, `complete=true`; las tres entradas quedaron con
`clase=pendiente` para clasificación posterior.

## Anuncios

Fuentes oficiales incluidas en la unión deduplicada:

1. [Tablón de anuncios de la sede electrónica](https://soba.sedelectronica.es/board/)
   (Gestiona). Una página, un aviso, sin botón «Mostrar más» en esta lectura.
   Publicación `2026-10-09`; expediente `298/2026`; procedimiento «Actos
   Públicos y Distinciones Honoríficas»; categoría original «Anuncios»;
   descripción «Anuncio de la obra realizada: Camino Herada-Landías.» La URL
   del documento es
   [preview oficial](https://soba.sedelectronica.es/preview-document/3eca3b1b-dbd7-47dc-a6bc-31209685dc17).
2. [Inicio de la sede](https://soba.sedelectronica.es/info.0). La lista de
   anuncios expuestos enlaza el mismo UUID y se deduplica frente al tablón; no
   aporta anuncios adicionales en la lectura.
3. [Tablón/archivo municipal](https://www.soba.es/ayuntamiento/bandos). La
   tabla expone dos bandos con PDF adjunto: «CIERRE TEMPORAL DE LAS OFICINAS
   MUNICIPALES POR INCENDIO» y «BANDO DE LA ALCALDÍA SOBRE CORONAVIRUS». La
   página no publica fecha, expediente, procedimiento ni categoría para estas
   filas. Los PDFs contienen, respectivamente, fecha de firma `2021-12-22` y
   fecha textual `2020-03-13`; se preservan como evidencia y no se atribuyen
   como fechas de publicación. La fila que enlaza al tablón y el PDF de acceso
   a la sede son navegación/instrucciones, no avisos, y no se cuentan.
4. Se abrió el [calendario del archivo para noviembre de 2026](https://www.soba.es/ayuntamiento/bandos?date=2026-11): repite los mismos adjuntos y
   no ofrece otra lista de avisos. La página municipal enlaza el mismo tablón
   Gestiona, no una réplica distinta.

Las solicitudes directas devolvieron HTTP 200 para las páginas y los adjuntos.
La captura de anuncios contiene tres entradas únicas: un aviso activo de
Gestiona y dos avisos del archivo web. No se aplican filtros de materia,
categoría o fecha. El Boletín Oficial de Cantabria general y el servicio de
contratación separado no se tratan como tablones municipales; el ayuntamiento
no enlaza una edición municipal dedicada de ninguno de ellos desde las fuentes
revisadas.

## Planeamiento / salida de proyectos

Se verificó la capa oficial [SIUCAN, Figura de Planeamiento Vigente](https://geoservicios.cantabria.es/inspire/rest/services/Urbanismo/MapServer/7)
del Gobierno de Cantabria y se consultó por `CodINE='39083'`. La respuesta
devuelve un registro: «Normas Subsidiarias tipo A (art. 91-a del RD 2159/1978)»;
aprobación `1991-03-15`, publicación BOC `1991-04-02`, órgano `CROTU`. Se
mantiene la salida normal de proyectos con este registro separado de los
anuncios. El servicio declara que es una compilación informativa, que replica
originales oficiales y que no es vinculante; su metadato de capa indica
actualización de 2013. Por ello no se interpreta como inventario de nuevos
expedientes en tramitación, y no se inventan geometrías o coordenadas. Para
actos y modificaciones nuevas, consultar también el tablón y los boletines
oficiales que correspondan.

No se verificó un registro público municipal de licencias concedidas:
`licencias.enabled=false`. `schedule.enabled=false` y
`geocode.jitter_missing=false`.

## Evidencia local

Las respuestas originales se guardan en `evidence/`: `sede-board.html`,
`sede-home.html`, `municipal-archive.html`, `municipal-calendar-2026-11.html`,
`siucan-planning.json`, `anuncios.jsonl`, `anuncios_state.json`, y la salida
`proyectos.jsonl`. Los dos PDFs de avisos del archivo también se guardan allí.
La lista del tablón no tuvo paginación en vivo; la prueba determinista de
`municipio.test_soba` simula dos páginas Gestiona, valida el recorrido de la
segunda página y la unión de filas. También verifica la captura de un aviso
municipal no urbanístico.
