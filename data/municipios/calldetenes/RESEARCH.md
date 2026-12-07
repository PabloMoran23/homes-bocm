# Calldetenes — investigación de fuentes

## Tablones y archivos oficiales

| Fuente | URL pública | Cobertura verificada |
|---|---|---|
| e-Tauler del Ayuntamiento, servicio del Consorci AOC | [https://tauler.seu-e.cat/inici?idEns=803700000](https://tauler.seu-e.cat/inici?idEns=803700000) | Tablón vigente e histórico. La portada municipal y Transparencia enlazan al mismo tablón AOC. |
| API pública del e-Tauler | [https://tauler.seu-e.cat/api/edictes?page=0&ens=803700000&locale=ca](https://tauler.seu-e.cat/api/edictes?page=0&ens=803700000&locale=ca) | 948 edictos en 95 páginas de 10 registros (última página: 8). Incluye los elementos marcados ACTIU e HISTORIC; no se filtró por estado, categoría, materia ni fecha. |
| Archivo municipal de documentación complementaria | [https://www.calldetenes.cat/ajuntament/18-tauler-danuncis/](https://www.calldetenes.cat/ajuntament/18-tauler-danuncis/) | Tres páginas públicas: URL base, `?pag=2` y `?pag=3`. Se capturaron 53 URL de entrada únicas y los documentos enlazados desde ellas. |
| Transparencia: Tauler d'edictes i anuncis | [https://seu-e.cat/ca/web/calldetenes/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis](https://seu-e.cat/ca/web/calldetenes/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) | Página institucional informativa que vuelve a enlazar al mismo e-Tauler; no es un segundo listado. |

La web municipal describe el e-Tauler como el servicio oficial para publicar edictos electrónicos. El API AOC comunica `totalEdictes: 948` y `amagarHistoric: false` para la entidad `803700000`. La lectura visitó las 95 páginas del API y las tres páginas del archivo municipal. Se unieron ambas fuentes sin filtros y se conservaron los documentos del archivo municipal como entradas con identidad propia. El archivo municipal se presenta como documentación complementaria a los anuncios, por lo que algunas entradas son documentos o expedientes publicados, no necesariamente un segundo edicto con su propia fecha de exposición.

## Captura local

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`, el 2026-12-06. Resultado: `status=ok`, 1.001 filas, 98 páginas/listados visitados en total y `truncated=false` (`complete=true`). El detalle de cobertura:

- e-Tauler AOC: 948 filas; las 948 conservan título, descripción, clasificación original y fecha de publicación. 942 incluyen fecha de retirada. Se conservaron expediente y nombre de archivo acreditados por la evidencia firmada en las 948; 948 filas incluyen enlace de documento/evidencia.
- Fechas de publicación AOC documentadas: 2018-11-09 a 2026-12-01. No se asignaron fechas a entradas del archivo municipal porque sus páginas solo acreditan fecha de última actualización, no fecha de publicación del edicto.
- Archivo municipal: 53 URL únicas en las tres páginas; 53 descripciones y 50 entradas con documentos adjuntos enlazados. Las páginas no proporcionan categoría ni fecha de publicación/fin en el listado.
- El detalle AOC del edicto `803700000_763` (publicado el 2018-11-14) responde 403 porque está retirado. Su evidencia electrónica oficial sigue accesible y acredita expediente `X2018000527` y archivo `GENE2018000519VOIDv2.pdf`; se guardaron esos datos y el enlace de evidencia como alternativa oficial.
- No se detectaron fallos de página, bucles ni topes. Las filas nuevas quedan con `clase: pendiente`, conforme al pipeline compartido.

Archivos de evidencia generados: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y otras fuentes

La página municipal [Normativa urbanística - POUM](https://www.calldetenes.cat/ajuntament/normativa/normativa-urbanistica-poum/) enlaza la documentación oficial del POUM en aprobación inicial, además del registro urbanístico de la Generalitat. Se conserva el output normal de proyectos (`proyectos.enabled: true`) como un registro documental del POUM, sin inventar fecha ni geometría. El output no afirma que haya geometría de proyectos individuales.

La página de avisos y anuncios del Ayuntamiento, la página informativa de Transparencia y el e-Tauler conforman las fuentes municipales/dedicadas capturadas. El Butlletí Oficial de la Província de Barcelona general, CIDO y el perfil de contratante son servicios distintos; no se contabilizan como faltantes del tablón municipal. El archivo municipal mantiene documentación complementaria, no una réplica íntegra del BOP.

No se verificó un registro público municipal de licencias concedidas. `licencias.enabled` y `schedule.enabled` quedan desactivados, y `geocode.jitter_missing` queda en `false`.
