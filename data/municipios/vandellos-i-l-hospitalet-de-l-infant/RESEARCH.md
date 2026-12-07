# Captura municipal: Vandellòs i l'Hospitalet de l'Infant

## Fuentes oficiales consultadas

- [Seu electrònica municipal](https://vandellos-hospitalet.eadministracio.cat/info.0): enlaza expresamente el e-Tauler oficial de AOC con el identificador de ente `4316280001`.
- [e-Tauler AOC del municipio](https://tauler.seu.cat/inici.do?idens=4316280001), que redirige a la [aplicación pública](https://tauler.seu-e.cat/inici?idEns=4316280001). La aplicación expone el listado paginado y los detalles en su API pública. La consulta recupera los estados `ACTIU` y `HISTORIC`, sin filtro por tema o categoría, más el detalle y los documentos de cada edicto.
- [Tauler d'edictes i anuncis de la seu-e.cat](https://seu-e.cat/ca/web/vandellosilhospitaletdelinfant/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis): réplica municipal dedicada, con una tabla pública fechada y enlaces a los edictos. Su fila vigente se añade a la unión; los registros repetidos se deduplican por descripción y fechas.

## Captura verificada

La captura local se ejecutó el 2026-12-07 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. El resultado guardado en `evidence/anuncios.jsonl` contiene 215 avisos únicos y `evidence/anuncios_state.json` indica `complete: true`.

- AOC: 23 páginas de listado visitadas (página 0 del estado activo y páginas 0–21 del histórico), más los detalles de 214 edictos únicos. El estado activo devolvió 1 aviso y el histórico 214 elementos; uno estaba repetido entre estados y se deduplicó. La captura conserva 1 elemento `ACTIU` y 213 `HISTORIC`.
- Réplica seu-e.cat: una página de tabla consultada; contiene un aviso propio de licencia ambiental que no se repite en los registros de AOC. Se capturaron el PDF enlazado y los metadatos de expediente.
- Total deduplicado: 215 avisos. Todos tienen título/descripción, fecha de publicación, fecha de retirada y al menos un enlace de documento. En 214 constan categorías originales de AOC; el expediente está disponible en la fila de la réplica. Ninguno expone procedimiento. Las categorías de AOC se conservan literalmente, por ejemplo `Edictes i anuncis Ajuntament`, `Edictes i anuncis Externs`, `Intern` y `Externs`.
- Fechas de publicación observadas: 2017-01-17 a 2026-11-04. Fechas de retirada: 2019-01-01 a 2026-12-31. Las fechas se normalizan a ISO y solo se escriben cuando la fuente las da.
- No se encontró una página fallida, límite de páginas ni truncamiento en la ejecución; los archivos JSONL y de estado guardados son la evidencia de la lectura.

La ruta `/board/` de la sede esPublico respondió con la página oficial **«Pàgina deshabilitada»**. La sede enlaza en su lugar el e-Tauler AOC accesible y la tabla dedicada de seu-e.cat, ambos consultados. La portada municipal también enlaza un geoportal urbanístico, pero no se verificó un feed público fiable de proyectos o planeamiento con registros individualizados; por eso `proyectos.enabled` permanece en `false`. Las licitaciones del perfil de contratante y el BOPT general son servicios separados y no se consideran tablones municipales omitidos.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_vandellos_i_l_hospitalet_de_l_infant` cubre avisos no urbanísticos, paginación, estados y fallo parcial de página.
