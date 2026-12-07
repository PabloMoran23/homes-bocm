# Albesa: anuncios y cobertura municipal

## Resultado de la captura

El 2026-12-06 se leyó el tablón público municipal [Tauler d'anuncis](https://albesa.eadministracio.cat/board), servido por esPublico Gestiona. Se utilizó el lector compartido `municipio.gestiona_board` mediante `anuncios.enabled: true` y la URL oficial en el manifest.

- Respuesta HTTP 200; una página consultada, cero clics de paginación; 8 avisos únicos.
- La tabla indicaba «Mostrant: Tots» y no presentaba control de página siguiente. El lector comprobó la tabla completa. El estado de captura quedó `complete: true` y `truncated: false`.
- Fechas de publicación expresas: 2026-09-25 (1), 2026-10-19 (1), 2026-11-06 (1), 2026-11-26 (1) y 2026-12-04 (4). Ninguna fila muestra fecha de fin.
- Las ocho filas conservan categoría original `Anuncis`; conservan procedimiento, expediente, descripción y enlace de vista del documento. Los procedimientos y expedientes figuran por aviso en `evidence/anuncios.jsonl`; no se infieren fechas.
- La muestra incluye oferta de empleo, modificación de planeamiento, delimitación ambiental, cortes de caminos, contratación, proyecto de punto de recarga y adhesión a un reglamento. No se aplicaron filtros por tema.
- Evidencia local: `evidence/albesa-board.html`, `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Fuentes y alcance

1. **Tablón municipal vigente (capturado):** [https://albesa.eadministracio.cat/board](https://albesa.eadministracio.cat/board). La página es la lista oficial dedicada y expone las columnas Document, Expedient, Procediment, Categoria, Descripció y Data de Publicació. Los enlaces de cada documento van a URLs absolutas `https://albesa.eadministracio.cat/preview-document/{UUID}`. El lector compartido de Gestiona extrae esos datos y genera IDs estables a partir de la sede y el UUID.
2. **Acceso desde la web municipal:** [Seu Electrònica](https://www.albesa.cat/tramits) enlaza el Tauler Electrònic. La ruta municipal [https://www.albesa.cat/ajuntament/tauler-dedictes](https://www.albesa.cat/ajuntament/tauler-dedictes) redirige al mismo tablón de Gestiona, por lo que no es una segunda fuente.
3. **Página de avisos y pregones:** [https://www.albesa.cat/actualitat/avisos-pregons](https://www.albesa.cat/actualitat/avisos-pregons) respondió correctamente e indicó «Actualment no hi ha elements dins d'aquesta carpeta». Es una carpeta de actualidad municipal sin publicaciones que añadir en la visita. No se equipara a un archivo histórico del tablón.
4. **Transparencia supramunicipal de la Seu-e:** [Tauler d'edictes i anuncis](https://seu-e.cat/ca/web/albesa/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis) documenta la sección de transparencia y la frecuencia de actualización, pero no expone en esa página una lista de anuncios distinta que pueda capturarse. La Seu Electrònica de Albesa remite al tablón anterior.

Se revisaron las superficies mencionadas y sus enlaces públicos. No se encontró un archivo histórico accesible separado del tablón vigente. El resultado representa todos los avisos que expuso el tablero en la consulta, no publicaciones retiradas que no aparezcan en un archivo. El [BOP de Lleida](https://ebop.diputaciolleida.cat/bop/) general y el [Perfil del Contractant d'Albesa](https://contractaciopublica.gencat.cat/ecofin_pscp/AppJava/cap.pscp?reqCode=viewDetail&idCap=821359&cap=Ajuntament%20d%27Albesa) son servicios distintos; quedan fuera del alcance de captura municipal definido para este adaptador.

## Planeamiento, licencias y calendario

La página municipal [Informació Urbanística](https://www.albesa.cat/ajuntament/informacio-urbanistica) enlaza visores de cartografía y planeamiento vigente, además de normativa de la Generalitat. Son fuentes de consulta cartográfica/normativa, no un registro verificable de proyectos municipales publicados. Por eso `proyectos.enabled: false`; no se emite un inventario de proyectos a partir del visor. No se verificó un registro público de licencias concedidas (`licencias.enabled: false`). No se encontró un calendario oficial de expedientes/programación (`schedule.enabled: false`).

El código INE configurado es `25008`; provincia `Lleida`; comunidad autónoma `catalunya`. Los campos geométricos faltantes no se alteran (`geocode.jitter_missing: false`).

## Verificación local

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_albesa` pasó 3 pruebas: aviso no urbanístico con categoría/procedimiento/expediente/fecha, lectura deduplicada de dos páginas y truncamiento al fallar una página posterior. También se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`; devolvió 8 filas, 0 clics y captura completa.
