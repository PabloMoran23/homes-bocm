# San Lorenzo de la Parrilla — INE 16191

Investigación y captura pública: 6 de diciembre de 2026.

## Tablón municipal

Fuente oficial: [Tablón de anuncios de la sede electrónica](https://sanlorenzodelaparrilla.sedelectronica.es/board/), sede Gestiona de `sanlorenzodelaparrilla.sedelectronica.es`. El manifest configura `anuncios.enabled: true` y esa URL; el adapter declarado es `municipio.adapters.san_lorenzo_de_la_parrilla:SanLorenzoDeLaParrillaAdapter`, que delega en el lector Gestiona compartido.

La lectura completa del 2026-12-06 visitó una página del tablón y no necesitó llamadas de paginación (`clicks: 0`, `complete: true`, `truncated: false`). No apareció control «Mostrar más» ni enlace a un archivo histórico público en la página consultada. No se encontró una segunda lista o réplica municipal dedicada. La página principal de la sede enlaza al perfil del contratante independiente; esa plataforma no forma parte del tablón municipal y queda fuera de esta captura. El BOP general de Cuenca también queda fuera de alcance.

Resultado: 3 avisos, todos conservados sin filtro por tema. La sede publicó categoría `Anuncios` y procedimiento para cada uno:

| Título | Publicación | Expediente | Procedimiento | URL documental |
|---|---|---|---|---|
| Anuncio modificación de la ordenanza del ICIO | 2026-11-25 | 346/2026 | Aprobación o Modificación de Ordenanza Fiscal Reguladora | https://sanlorenzodelaparrilla.sedelectronica.es/preview-document/ca8183c7-a67b-4c6a-8df2-d981d14971cb |
| Anuncio presupuesto 2026 | 2026-11-25 | 415/2026 | Elaboración y Aprobación del Presupuesto | https://sanlorenzodelaparrilla.sedelectronica.es/preview-document/074b6a2e-26fc-49a6-9d39-84fea3062fcd |
| LISTADO DE CANDIDATOS AL JURADO 2025-2026 | 2025-01-29 | 44/2025 | Procedimiento Genérico | https://sanlorenzodelaparrilla.sedelectronica.es/preview-document/1d5f7a36-6d94-49b0-b9f2-575751e58460 |

No se mostraron fechas de fin. Los datos capturados, incluidos los tres avisos y el estado de lectura, están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento municipal

El Ayuntamiento mantiene el [archivo de Normativa Urbanística](https://www.sanlorenzodelaparrilla.es/ayuntamiento/normativa-urbanistica) con enlaces documentales de la Delimitación de Suelo Urbano y sus modificaciones puntuales. Este inventario municipal es una fuente verificable de planeamiento; por eso `proyectos.enabled: true`.

La lectura de esa página encontró 74 documentos: 22 del DSUO, 7 de la modificación 1, 12 de la modificación 2, 10 de la modificación 3, 22 de la modificación 4 y 1 de la modificación 5. Se emiten seis registros agrupados por instrumento, conservando todos sus enlaces en cada registro y usando como documento principal el archivo normativo o de planeamiento mejor identificado. El número de modificación y la fecha ISO presente en las rutas de modificaciones se conservan; no se asignan a fecha de aprobación o publicación. Las fechas semánticas de esos registros quedan vacías, igual que las coordenadas y geometrías no ofrecidas por el inventario. La salida de comprobación se guardó en `evidence/proyectos.jsonl`.

La sección incluye textos y planos del archivo municipal, pero no se verificó un feed vivo de expedientes de planeamiento con geometría ni fechas de acuerdos. No se consultaron páginas genéricas del BOP como sustituto del archivo. Como enlaces informativos adicionales, el Ayuntamiento mantiene su [página de Urbanismo](https://www.sanlorenzodelaparrilla.es/ayuntamiento/areas_servicios/urbanismo) y el acceso independiente al [perfil del contratante](https://sanlorenzodelaparrilla.sedelectronica.es/contractor-profile-list).

## Configuración y comprobaciones

- `licencias.enabled: false`: no se verificó un registro público de licencias concedidas.
- `schedule.enabled: false`: no se encontró un calendario municipal de publicaciones verificable.
- `geocode.jitter_missing: false`.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 3 filas, 0 clics, completa y sin truncamiento.
- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_san_lorenzo_de_la_parrilla`.
- La fuente del tablón solo expuso una página en esta lectura; no había paginación que recorrer. El lector compartido conserva la paginación Wicket para futuras lecturas si el listado crece.
