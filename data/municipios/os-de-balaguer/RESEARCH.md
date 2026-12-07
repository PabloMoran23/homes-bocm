# Os de Balaguer: fuentes oficiales y cobertura

## Tablón de anuncios

- La [Seu electrònica municipal](https://seu-e.cat/ca/web/osdebalaguer) enlaza explícitamente su «Tauler d'edictes» con el [e-TAULER de l'AOC](https://tauler.seu-e.cat/inici?idEns=2515690004), identificado por el código de entidad `2515690004`. La ficha de entidad de la [API pública del e-TAULER](https://tauler.seu-e.cat/api/ens/2515690004) confirma que corresponde al Ajuntament d'Os de Balaguer.
- La aplicación pública ofrece una API JSON de edictos y una consulta individual por id. La captura recorrió `https://tauler.seu-e.cat/api/edictes?ens=2515690004&locale=ca` y sus páginas `page=1`, `page=2` y `page=3` (10, 10, 10 y 1 registro; 4 páginas, 3 páginas adicionales), y consultó el detalle oficial de cada uno de los 31 identificadores. Se leyó también el catálogo público de clasificaciones. La paginación devuelve `totalEdictes=31`; no se filtró por materia, categoría ni fechas.
- Captura local ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: 31 anuncios, `complete=true`, sin páginas fallidas ni límite alcanzado. Los 31 registros que devolvió la API llevan la etiqueta `HISTORIC`, por lo que corresponden al archivo público disponible en esta lectura. En todos se documentan fechas de publicación y retirada (intervalo: 2019-11-12 a 2026-11-05 para publicación). Los 31 incluyen título, descripción, clasificaciones originales y referencias de documentos/diligencia; el API no ofrece campos separados de expediente o procedimiento en los registros revisados. La clasificación original se preserva completa, sin sustituir sus categorías.
- Los enlaces de documentos apuntan a la consulta oficial de metadatos de documento de AOC; la respuesta de detalle entrega UUID de edicto y diligencia. Cuando el edicto no trae adjuntos adicionales, esos dos enlaces son la evidencia/documentación disponible.
- Se identificó también la [Seu-e de transparencia municipal](https://seu-e.cat/ca/web/osdebalaguer/govern-obert-i-transparencia/accio-de-govern-i-normativa/urbanisme/planejament-urbanistic), que remite a RPUC y MUC, además de entradas municipales destacadas para convocatorias de personal y normativa urbanística. Son secciones informativas y enlaces a áreas, no un segundo archivo general de anuncios distinto del e-TAULER. La [web municipal](https://www.osbalaguer.cat/) conserva publicaciones y páginas temáticas; se usa su página POUM para planeamiento, no como sustituto del archivo oficial del tablón.
- El perfil de contratante aparece en la Seu-e como servicio separado. No se incorpora: es un feed de contratación independiente. Tampoco se incorporan el BOP de Lleida general ni el tablón de otros municipios.

## Planeamiento / salida normal

- La página municipal [POUM](https://www.osbalaguer.cat/ajuntament/informacio-urbanistica/poum) y la ficha de transparencia con enlaces oficiales a [RPUC](https://dtes.gencat.cat/rpucportal/) y [MUC](https://dtes.gencat.cat/muc-visor/) acreditan documentación vigente de planeamiento municipal. Se mantiene `proyectos.enabled: true`; el adaptador emite el registro del POUM con sus documentos publicados, sin inventar fecha, fase, geometría ni coordenadas. `publication_ready` queda en `false` porque no hay geometría de proyectos verificada.
- Licencias y agenda se dejan desactivadas. No se añade jitter a ubicaciones sin coordenadas (`geocode.jitter_missing: false`).

## Pruebas y estado

- `python -m unittest municipio.test_os_de_balaguer`: 2 pruebas correctas. Cubren la conservación de un anuncio de empleo (no urbanismo), paginación y extracción de documentos POUM.
- Captura de anuncios: 31 filas, 3 páginas adicionales y completa. Archivos locales de evidencia: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
