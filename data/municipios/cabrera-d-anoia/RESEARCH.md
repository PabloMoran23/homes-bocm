# Cabrera d'Anoia: fuentes y captura

## Tablón municipal

La página oficial [Anuncis / Edictes del Ayuntamiento](https://www.cabreradanoia.cat/ajuntament/anuncis-edictes?lang=ca) identifica e-Tauler como su tablón. Su enlace [Accés a l'e-Tauler](https://www.cabreradanoia.cat/url_etauler) redirige al servicio oficial del Consorci AOC en [https://tauler.seu-e.cat/inici?idEns=802880001](https://tauler.seu-e.cat/inici?idEns=802880001). La página de [Tauler d'edictes i anuncis de la sede Seu-e](https://seu-e.cat/ca/web/cabreradanoia/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) apunta al mismo tablón; es una referencia espejo, no una lista independiente.

El lector consulta el listado público completo de e-Tauler y sigue su paginación (`GET /api/edictes`, páginas desde `page=0`, tamaño 25). No filtra por tema, categoría, estado ni fecha. El listado devuelve tanto edictos activos como históricos; los detalles y los documentos publicados se resuelven desde la API pública oficial. Los enlaces de descarga proporcionados por AOC son URLs firmadas y temporales; el ID de edicto, el detalle público y el UUID del documento quedan conservados para volver a resolverlos.

Captura local verificada el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`:

- 372 avisos, 15 páginas consultadas (`page=0` a `page=14`; 14 páginas adicionales), `complete=true`, sin fallos de página, detalle o adjunto.
- 367 avisos con estado de fuente `HISTORIC` y 5 `ACTIU`; el archivo histórico visible está incluido en la unión.
- Fechas de publicación observadas: **2018-11-09** a **2026-12-02**. Fechas de retirada/exposición observadas: **2018-12-10** a **2027-12-31**. Los 372 registros tienen ambas fechas documentadas y se normalizan a ISO `YYYY-MM-DD`.
- Se conservan 31 valores distintos de materia/categoría; 366 registros tienen categoría, 370 procedencia y 368 tipo de documento. El detalle/descripción, el ID de expediente/edicto y la referencia de documento aparecen en los 372. Hay adjuntos oficiales en los 372.
- Las clasificaciones originales de e-Tauler se guardan completas en `classificacions`. Se extraen por separado `categoria`, `procedencia_fuente` y `tipo_documento_fuente`. La fuente no ofrece un campo separado de procedimiento; por eso `procedimiento` queda vacío en vez de reinterpretar la procedencia como procedimiento.
- IDs estables: `aoc-etau-802880001-<id_edicte>`. Los nuevos registros quedan `pendiente` para clasificación compartida.

La salida local está en [evidence/anuncios.jsonl](../../../evidence/anuncios.jsonl) y el estado de cobertura en [evidence/anuncios_state.json](../../../evidence/anuncios_state.json). No se encontró un segundo tablón municipal o una colección histórica municipal separada del e-Tauler enlazado.

## Planeamiento

La página de transparencia municipal para [Planejament urbanístic](https://seu-e.cat/ca/web/cabreradanoia/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic) enlaza el [RPUC de la Generalitat](https://planejamenturbanisme.territori.gencat.cat/rpucportal/index.html#/consulta/cercaPublic?municipiSel=08028&reqCode=cerca) y el [Mapa urbanístic de Catalunya para el municipio](https://dtes.gencat.cat/muc-visor/AppJava/home.do?municipi=08028&set-locale=ca). El RPUC proporciona un inventario verificable de expedientes y documentos; su búsqueda municipal devuelve nueve resultados en total y tres registros cuya localidad es exactamente Cabrera d'Anoia. Se capturaron esos tres expedientes con sus fechas, vigencia, rango y documentos:

- Normes subsidiàries de planejament, expediente `1984 / 000388 / N`, publicación **1984-10-05**.
- Modificació puntual de les Normes subsidiàries de planejament per a la requalificació de terrenys d'equipaments al sector de Castell, expediente `2014 / 055144 / N`, aprobación **2015-01-23**, publicación **2015-07-07**.
- Pla especial de reforma interior número 3, can Ros, expediente `2000 / 002736 / N`, aprobación **2001-01-17**, publicación **2001-03-05**.

Los documentos se sirven desde el endpoint público de documentos del RPUC. El adaptador deja `publication_ready: false` y `geometry_status: unavailable`: el inventario no aporta geometrías validadas y no se inventan coordenadas. La salida de comprobación se guardó en `evidence/proyectos.jsonl`.

## Fuentes útiles fuera de esta captura

- El Ayuntamiento enlaza su [Perfil de contractant](https://www.cabreradanoia.cat/ajuntament/perfil-de-contractant), alojado en la plataforma de contratación catalana. Es un servicio de contratación independiente, no el tablón de edictos.
- El [Butlletí Oficial de la Província de Barcelona](https://bop.diba.cat/) publica el boletín provincial general. No se incorpora como feed municipal porque no es el tablón municipal ni un archivo dedicado del mismo.

Estas fuentes pueden servir para consultas específicas, pero su ausencia no reduce la cobertura declarada del tablón municipal.
