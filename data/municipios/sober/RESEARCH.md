# Sober — fuentes y captura

## Tablón oficial

- Sede electrónica: <https://concellodesober.sedelectronica.gal/info.0>
- Tablón municipal consultado: <https://concellodesober.sedelectronica.gal/board/>
- La sede identifica esPublico Gestiona; se configura el lector compartido con `anuncios.enabled: true` y la URL oficial del tablón. No se filtra por tema, categoría o fecha.
- Se visitó `/board/` y se procesó la lista completa que devolvió: 8 avisos, 0 clics de paginación, `truncated: false` y `complete: true`. La página no presentó control «Mostrar más», paginador ni enlace a un archivo histórico. No se encontró una gazeta municipal separada. La ruta citada en algunos anuncios como `info.1` redirige a `/info.0` y no expone otro tablón.
- Captura local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Cada fila conserva el ID Gestione estable, título, URL de previsualización, expediente, descripción y las columnas publicadas de procedimiento, categoría y fecha. Las ocho filas tienen categoría original «Anuncios». Los procedimientos visibles incluyen Disposiciones/Disposicións Normativas, Procedimiento/Procedemento Xenérico, Subvenciones Solicitadas a Otra Administración y Contratacións. Las fechas explícitas de publicación van del 2023-06-14 al 2026-11-27. Las filas sin fecha fuente no se completan por inferencia.
- La lista incluye avisos de distintas materias: acta de proceso selectivo, bases de empleo, notificación sobre biomasa, acuerdos normativos, precio de comedor y ayudas de rehabilitación. Todos quedan con `clase: pendiente` para clasificación posterior.
- En la navegación también aparece el perfil de contratante (`https://concellodesober.sedelectronica.gal/contractor-profile-list`), que es un servicio distinto; no se incorpora al tablón municipal. El BOP de Lugo general tampoco se captura como feed separado. Las referencias a publicaciones provinciales dentro de un aviso municipal permanecen en la descripción/título disponible.

## Planeamiento

- Feed oficial consultado: [Rexistro de Ordenación do Territorio e Planeamento Urbanístico (ROTPG)](https://territorioeurbanismo.xunta.gal/gl/territorio-e-urbanismo/rexistro-de-ordenacion-do-territorio-e-urbanismo/buscador?provincia=27&concello=756&order=data&sort=DESC), filtrado por la entrada oficial de Sober (concello `756`, provincia `27`). El adaptador recorre los enlaces de paginación explícitos y deduplica por número de registro.
- La captura verificada de esa consulta devolvió 2 fichas en 1 página: `ROTPG/P/68/2026`, «CE PXOM de Sober localización petróglifo de Froxán» (aprobación 2026-08-20, inscripción 2026-08-28, sin fecha DOGA/BOP indicada), y `ROTPG/P/51/2023`, cambio de uso del sistema viario SE-V6 (aprobación 2023-03-23, publicación DOGA 2023-04-27, inscripción 2023-07-12). Los ZIP originales se enlazan desde cada registro. La ficha no aporta geometría.
- Esta es una cobertura del inventario de planeamiento inscrito que ofrece el ROTPG, no de expedientes municipales no inscritos ni de licencias. No hay un registro público fiable de licencias verificado; `licencias.enabled` queda desactivado. No se inventan coordenadas y `geocode.jitter_missing` permanece en `false`.

## Validación reproducible

- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sober` — 2 tests aprobados. Cubren un aviso de empleo (no urbanismo), paginación, fechas/categorías originales y deduplicación con señal de truncamiento ante repetición de página.
- Captura en vivo ejecutada con `municipio.anuncios_runner.update` y `manifest._output_dir` apuntando a `evidence/`: 8 filas; `status: ok`; `clicks: 0`; `truncated: false`.
