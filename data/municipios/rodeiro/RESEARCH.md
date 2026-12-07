# Rodeiro: fuentes oficiales y cobertura

## Anuncios

- Tablón oficial municipal: <https://rodeiro.sedelectronica.gal/board>.
- Página de inicio de la sede, que enlaza al taboleiro: <https://rodeiro.sedelectronica.gal/info.0>.
- La sede identifica ePublico como plataforma; no es un host `sedelectronica.es`, por lo que se configuró el lector municipal `adapter`.
- La página del taboleiro sirve una tabla `AdvertisementBoardListPanel` con documento, expediente, procedemento, categoría, descrición y data de publicación. Los documentos se abren mediante enlaces públicos `preview-document/<id>`.
- No se encontraron controles públicos de siguiente página, enlaces de archivo histórico ni paginador en la respuesta observada. La página anunció “Mostrando: Todos”. El lector sigue enlaces explícitos de página siguiente y conserva una marca de truncado ante bucles o topes.
- Captura en `evidence/` mediante `municipio.anuncios_runner.update`: 1 página del tablón, 2 avisos, 0 páginas siguientes, `truncated=false`. Los dos avisos tienen título/documento, expediente, procedimiento, categoría, descripción, fecha publicada y enlace al documento; no se publicó fecha de fin ni adjuntos separados.
- Fechas explícitas capturadas: `2026-11-25` y `2026-02-23`.
- La captura fue completa respecto al listado público actual devuelto por el tablón, pero no se halló un archivo histórico público en la sede; no se afirma cobertura histórica fuera de las páginas expuestas.
- El BOPPO permite consultar su colección provincial desde 2000 y ofrece búsqueda por entidade publicadora: <https://boppo.depo.gal/buscas-no-boppo>. Se documenta como enlace oficial útil, no como feed adicional municipal: es el boletín provincial general, no un taboleiro/arquivo dedicado a Rodeiro. La sede municipal ya muestra documentos con identificadores `an.bop.PONTEVEDRA...` cuando están publicados en el tablón.

## Planeamiento

- Página municipal dedicada al PXOM: <https://www.rodeiro.gal/pxom/>.
- La página identifica el PXOM de Rodeiro y publica apartados de ordenación e cartografía. La captura de proyectos produjo un registro del PXOM; el shortcode de WPFilebase para índice y tomos no se renderizó como enlaces PDF en la respuesta HTML, por lo que no se inventaron adjuntos ni fechas.
- No se verificó un inventario municipal consultable de expedientes de desarrollo urbanístico ni geometría por proyecto. El registro del PXOM es el único elemento de planeamiento recogido.
- Página histórica municipal de aprobación definitiva, como contexto del plan: <https://www.rodeiro.gal/a-conselleria-de-politica-territorial-obras-publicas-e-transportes-aproba-de-xeito-definitivo-o-plan-xeral-de-ordenacion-municipal-pxom-do-concello-de-rodeiro/>. La fecha histórica que contiene no se copió como fecha del registro actual del PXOM.

## Verificación

- `python -m unittest municipio.test_rodeiro`: 3 pruebas correctas (aviso no urbanístico, recorrido de páginas múltiples, validación de la página de planeamiento).
- Captura real con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, cargando el manifest y asignando `_output_dir` a `evidence/`: anuncios `status=ok`, `rows=2`, `clicks=0`, `truncated=false`; proyectos `rows=1`.
- Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`, `evidence/proyectos.jsonl`.
