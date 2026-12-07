# La Romana — INE 03114

## Fuentes oficiales verificadas

- [Tauler d'anuncis / Tablón de anuncios de la sede electrónica](https://laromana.sedelectronica.es/board/): sede municipal Gestiona, consulta pública sin autenticación. La página ofrece el listado municipal y paginación «Mostrar más». Se configura el lector compartido `municipio.gestiona_board`; se conservan todos los avisos expuestos, sin filtros por materia, categoría o fecha.
- [Plan General](https://aytolaromana.es/aprobacion-municipio/): página municipal con el dossier del plan vigente y la Modificación Puntual 7. El adaptador conserva la página fuente y los enlaces municipales de los documentos. Es un inventario estático del plan, no un registro de proyectos en trámite y no ofrece geometría verificada.
- [Noticias de Urbanismo](https://aytolaromana.es/category/noticias-de-urbanismo/): sección municipal revisada. En la consulta sólo se encontró una nota sobre el horario de atención de la oficina, no un registro adicional de expedientes ni un tablón oficial.
- La sede enlaza desde documentos a publicaciones del [Boletín Oficial de la Provincia de Alicante](https://www.diputacionalicante.es/boletin-oficial-de-la-provincia/). El BOP general y las plataformas de contratación independientes no forman parte del tablón municipal y no se incorporan a esta captura.

## Captura de anuncios

Lectura local en vivo el 2026-12-06 con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`:

- Resultado: `status=ok`, 28 avisos, 1 petición «Mostrar más» (2 páginas del listado), `truncated=false`, estado `complete=true`.
- Las 28 filas tienen ID/documento Gestiona, URL oficial de vista previa, título, expediente, descripción, procedimiento, categoría original y fecha de publicación documentados por la tabla.
- Fechas de publicación observadas: 2026-02-25 a 2026-11-12. No se asignaron fechas de fin no expuestas.
- Categorías originales: Ocupació pública (18), Ordenances i reglaments (4), Òrgans de govern (3), Anuncis (3). Procedimientos: Selecciones de Personal y Provisiones de Puestos (18), Convocatoria de El Pleno (3), Planificación y Ordenación de Personal (2), Disposiciones Normativas (2), Aprobación o Modificación de Ordenanza Fiscal Reguladora (1), Elecciones (1), Contrataciones Patrimoniales (1). Se incluyen materias no urbanísticas como empleo, órganos de gobierno, normativa, elecciones y contratación patrimonial.
- La sede sólo expuso el tablero corriente en la página revisada; no había enlace a un archivo histórico de anuncios. Por ello, `complete` describe la lectura completa de las páginas ofrecidas en esta consulta, no una recuperación de anuncios retirados o históricos. No se encontró una réplica oficial municipal adicional.
- Evidencia preservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento, licencias y límites

El inventario normal de proyectos está habilitado para conservar el dossier del Plan General municipal como un registro con los documentos enlazados en la página (plan, modificación puntual, planos, normas y documentos de aprobación). El inventario observado fue un registro con 18 enlaces municipales. No hay fechas de aprobación asignadas por el adaptador: los nombres de archivos y la fecha de carga de WordPress no se usan como fechas del expediente. No se verificaron geometría ni un feed continuo de nuevos proyectos, así que `publication_ready` es falso y la cobertura de proyectos es parcial. El resultado de la comprobación en vivo está en `evidence/proyectos.jsonl`.

No se localizó un registro público fiable de licencias concedidas; `licencias.enabled=false`. La captura de anuncios es independiente y permanece habilitada. La ejecución programada queda deshabilitada hasta una verificación posterior de cobertura y operación. Las coordenadas no se inventan y `geocode.jitter_missing=false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_romana`: 2 pruebas aprobadas.
- Las pruebas comprueban que un anuncio electoral no urbanístico se conserva, que se recorre una segunda página Wicket y que el inventario de planeamiento conserva enlaces oficiales de documentos.
