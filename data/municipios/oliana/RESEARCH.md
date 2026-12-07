# Investigación de anuncios y cobertura urbanística: Oliana

## Tablón oficial

- La sede electrónica municipal enlaza el **Tauler d'edictes** de AOC en `https://tauler.seu.cat/inici.do?idens=2514970005`; redirige al lector público `https://tauler.seu-e.cat/inici?idEns=2514970005`.
- La misma sede ofrece **Tauler d'edictes històric**. El portal AOC lo expone como estado `HISTORIC` en el mismo listado, además de los avisos `ACTIU`; no es necesario inferir un archivo por fecha.
- El cliente público carga `https://tauler.seu-e.cat/api/edictes` con paginación de 25 registros, y `GET /api/edictes/{id}?ens=2514970005&locale=ca` para metadatos y documentos. El lector solicita las listas activas e históricas completas, recupera los detalles, conserva las clasificaciones originales, y no filtra por tema, categoría ni fecha. IDs estables derivan del código AOC del ente y `id_edicte`.
- La ruta de detalle y el endpoint oficial `/api/edictes/{id}/evidencia?ens=2514970005` quedan asociados a cada anuncio con documentos. Los enlaces de evidencia son URLs públicas del propio tablón.

## Captura en vivo

Lectura realizada el **2026-12-06** mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`.

- Lista vigente: 1 página, 7 anuncios `ACTIU`.
- Archivo histórico: 16 páginas, 387 anuncios `HISTORIC`.
- Total deduplicado: **394 anuncios**, 17 páginas de lista visitadas. El estado de la captura informa `complete: true`; no hubo páginas fallidas ni límite alcanzado.
- Fechas de publicación documentadas: **2018-11-09 a 2026-11-24**. Los 394 registros tenían fecha de publicación, descripción, categoría original y documento de evidencia. 383 tenían fecha de retirada/exposición final y 11 no ofrecían procedimiento/origen; esos valores se dejan vacíos cuando la fuente no los proporciona.
- Los datos `Matèria`, `Matèries`, `Tipus de document` y `Procedència` se conservan en `clasificaciones_originales` y también se exponen como `categoria`/`procedimiento`. No se asignan clases editoriales durante la captura: el pipeline marca todo como `pendiente`.
- Se conservaron los JSON públicos de las 17 respuestas de lista y la salida `anuncios.jsonl`/`anuncios_state.json` bajo `evidence/`.

## Otras fuentes oficiales revisadas

- La web municipal mantiene noticias en `https://www.ajuntamentoliana.cat/news`, publicaciones con documentos en `https://www.ajuntamentoliana.cat/fitxers/` y documentos agrupados en `https://www.ajuntamentoliana.cat/fitxers/documents`. Son noticias y repositorios generales, no otro tablón ni un archivo oficial de edictos; algunas publicaciones remiten expresamente al tauler. Se conservan como enlaces de consulta y no se mezclan noticias/editoriales con avisos oficiales, ni se usa el repositorio de documentos como lista de avisos.
- La sede enlaza el perfil de contratante. Es una plataforma de contratación separada, por lo que queda fuera de esta captura. El BOP de Lleida es un boletín provincial general y también queda fuera; los edictos municipales publicados en el e-TAULER sí se capturan.

## Planeamiento y licencias

- La sede enlaza el **RPUC** y el **MUC** de la Generalitat para consultar el planeamiento urbanístico. El RPUC consultado permite localizar, entre otros, el POUM d'Oliana (`https://dtes.gencat.cat/portalAA/AppJava/consultaPlansInformacio.do?pagingPageexpedientsId=275&reqCode=search`); es una consulta de planes/documentos, no un feed fiable de publicaciones de proyectos con registros municipales capturables de forma completa. Por eso `proyectos.enabled: false`. Los anuncios urbanísticos publicados siguen presentes en el e-TAULER.
- No se verificó un registro público completo de licencias concedidas; formularios y trámites no acreditan un feed de resoluciones. `licencias.enabled: false`.
- No se modifican coordenadas ni se infieren fechas o geometrías.
