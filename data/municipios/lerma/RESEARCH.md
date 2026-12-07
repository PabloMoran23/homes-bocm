# Lerma (Burgos): fuentes y cobertura

## Tablón municipal

- Fuente oficial configurada: [Tablón de anuncios de la sede electrónica de Lerma](https://lerma.sedelectronica.es/board/), plataforma Gestiona en `lerma.sedelectronica.es`.
- La sede municipal también enlaza el tablón desde su [página de inicio](https://lerma.sedelectronica.es/). La web municipal alojada por la [Diputación de Burgos](https://lerma.burgos.es/inicio) es un portal informativo, no se verificó allí un tablón municipal duplicado ni un archivo de números propio. El [directorio oficial de la sede](https://lerma.sedelectronica.es/ownership) identifica la sede municipal.
- Gestiona presenta en el tablón el selector `Mostrando: Todos`, el buscador y el listado con documento, expediente, procedimiento, categoría, descripción y fecha de publicación. La página examinada no ofrece paginador, control «Mostrar más» ni enlace de archivo. El lector compartido consultó la URL oficial y no necesitó llamadas de paginación en esta captura (`clicks: 0`).
- Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: 4 anuncios; estado `complete: true`, `truncated: false`. Todos se conservaron sin filtrar y quedaron `pendiente` de clasificación. Categorías originales: 4 `Bandos`. Procedimientos: 3 `Procedimiento Genérico`, 1 `Fiestas`. La fuente informa título, expediente, procedimiento, categoría, descripción y publicación para los cuatro; no mostró fecha de fin. Las fechas publicadas conservadas son 2026-12-03, 2026-11-27, 2026-11-19 y 2026-11-06. Los registros enlazan a su página oficial `preview-document`; el listado no aporta URL de adjunto directa. La página de vista previa verificada da acceso al PDF oficial.
- La evidencia consultada no revela un archivo público separado ni otros listados oficiales municipales. El BOP general de Burgos no se incorpora: es un boletín provincial general, no una réplica dedicada al tablón municipal. Tampoco se incluye el perfil/plataforma de contratación independiente. No hay fallo ni límite detectado en la lectura del listado expuesto; la cobertura temporal de documentos ya retirados no se puede afirmar porque la sede no expone un archivo en la página revisada.

## Planeamiento y otros pasos

- Se revisó la web oficial municipal `https://lerma.burgos.es/` y la sede. La web municipal contiene información y documentos relacionados con urbanismo, pero no se verificó un feed fiable, completo y estructurado de instrumentos o expedientes de planeamiento; por eso `proyectos.enabled: false`. Esta decisión no afecta a la captura de anuncios del tablón, donde se mantienen anuncios de cualquier materia.
- No se verificó un registro público completo de licencias concedidas: `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `python -m unittest municipio.test_lerma`: 2 pruebas correctas. Cubren un anuncio de empleo (no urbanismo), conservación de campos y fechas, y lectura de una segunda página Wicket sin truncamiento.
- Captura ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 4 filas, 0 clics, `truncated=false`.
