# Avinyonet del Penedès: fuentes municipales

## Tablón de anuncios

La web municipal enlaza el **Tauler d'anuncis** desde su sede electrónica. La página intermedia redirige al servicio oficial e-TAULER de AOC para el código de entidad `801370005`:

- [Seu electrònica municipal](https://www.avinyonet.org/seu-electronica)
- [Tauler oficial e-TAULER](https://tauler.seu-e.cat/inici?idEns=801370005)
- [API pública de avisos](https://tauler.seu-e.cat/api/edictes?ens=801370005&locale=ca)

La API devuelve el archivo histórico junto con los avisos vigentes. La captura del 2026-12-06 recorrió las 27 páginas anunciadas por la API (10 registros por página), consultó el detalle y la evidencia firmada de cada aviso visible y produjo 266 registros con ID estable. La respuesta del archivo contenía 267 entradas: 264 `HISTORIC`, 2 `ACTIU` y una entrada `NO_VISIBLE`, excluida porque no es un aviso público visible. La lectura terminó completa, sin errores ni páginas truncadas.

Los 266 registros tienen fecha de publicación documentada, entre 2017-05-11 y 2026-11-24; 264 incluyen fecha de retirada. La evidencia firmada aporta expediente y nombre de archivo en los 266. Se conservaron los enlaces estables de documento y evidencia, las clasificaciones originales de AOC, y 206 referencias externas enlazadas por el propio tablón. Las materias incluyen urbanismo, recursos económicos, ordenanzas, personal, gobierno, medio ambiente, población, expropiaciones, patrimonio, tráfico, subvenciones y otras. La captura no filtra por tema, fecha ni categoría.

La página y API públicas respondieron correctamente. No se detectaron gaps en las páginas expuestas por e-TAULER. Las referencias a anuncios del [BOPB](https://bop.diba.cat) se conservan dentro del registro correspondiente. No se recorre el BOPB general ni el [perfil municipal de contratación](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&idCap=7492773), porque son feeds provinciales o de contratación separados del tablón municipal; el tablón no se considera incompleto por omitirlos.

## Planeamiento y proyectos

La Diputació de Barcelona aloja el inventario oficial municipal de urbanismo. Se recorrieron las páginas dedicadas al [planeamiento urbanístico y cartografía](https://avinyonetdelpenedes-prd.diba.cat/seu-electronica/informacio-oficial/urbanisme-obra-publica-i-cartografia), concretamente:

- [Franja de prevención de incendios](https://avinyonetdelpenedes-prd.diba.cat/seu-electronica/informacio-oficial/urbanisme-obra-publica-i-cartografia/planells-franja-prevencio-incendis-provisional)
- [POUM](https://avinyonetdelpenedes-prd.diba.cat/seu-electronica/informacio-oficial/urbanisme-obra-publica-i-cartografia/poum)
- [Modificaciones del POUM](https://avinyonetdelpenedes-prd.diba.cat/seu-electronica/informacio-oficial/urbanisme-obra-publica-i-cartografia/modificacions-del-poum)
- [Planes directores](https://avinyonetdelpenedes-prd.diba.cat/seu-electronica/informacio-oficial/urbanisme-obra-publica-i-cartografia/plans-directors)
- [Catálogo de masías y casas rurales](https://avinyonetdelpenedes-prd.diba.cat/seu-electronica/informacio-oficial/urbanisme-obra-publica-i-cartografia/cataleg-de-masies-i-cases-rurals)
- [Catálogo de caminos](https://avinyonetdelpenedes-prd.diba.cat/seu-electronica/informacio-oficial/urbanisme-obra-publica-i-cartografia/cataleg-de-camins)
- [Proyectos y obras municipales](https://avinyonetdelpenedes-prd.diba.cat/seu-electronica/informacio-oficial/urbanisme-obra-publica-i-cartografia/projectes-i-obres-municipals)

La captura de planeamiento produjo 22 documentos enlazados, deduplicados por URL. Son documentos del POUM y anexos (12), proyectos y obras (7), y un elemento de cada una de las páginas de prevención de incendios, planes directores y catálogo de caminos. No se encontraron enlaces de documentos en la página del catálogo de masías. Las páginas no documentan fechas de publicación para esos archivos ni publican geometrías de proyecto verificables; por ello esas propiedades se dejan vacías y `publication_ready` es falso. La captura es un inventario de documentos publicados, no una confirmación de vigencia o ejecución.

## Verificación local y evidencias

Prueba ejecutada con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_avinyonet_del_penedes`: 3 pruebas correctas, incluyendo un aviso de personal no urbanístico y paginación entre varias páginas.

La captura en vivo se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. Allí se guardaron `anuncios.jsonl`, `anuncios_state.json`, las 27 respuestas JSON paginadas, detalles y evidencias firmadas, y el inventario separado `proyectos.jsonl`.
