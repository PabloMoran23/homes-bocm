# Alcàsser: fuentes oficiales y cobertura

Investigación realizada el 7 de diciembre de 2026. La captura local del tablón se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Tablón municipal

- Fuente principal: [Tauler d'anuncis de la Seu Electrònica d'Alcàsser](https://alcasser.sedelectronica.es/board/), plataforma Gestiona. Se configura con el lector compartido `municipio.gestiona_board`; el adaptador municipal mantiene `portal.adapter` y extrae aparte el planeamiento.
- La lectura pública respondió con filas y paginador «Mostrar més». `anuncios_runner.update` siguió dos llamadas AJAX con sesión y visitó tres páginas (10 + 10 + 1 filas); devolvió 21 registros y `truncated=false` (`complete=true`). No se aplicaron filtros de fecha, tema ni categoría.
- Categorías originales: Anuncis (11), Ajudes i Subvencions (6), Ocupació pública (3), Urbanisme (1). Incluye avisos de empleo público y bases de taller de empleo, además de publicaciones de tributos, subvenciones/ayudas, bandos/concursos y planeamiento. Todas las capturas quedan con `clase: pendiente`.
- Metadatos de origen conservados cuando existen: título, UUID, enlace HTTP(S) de vista del documento, expediente, procedimiento, categoría, descripción y fecha explícita de publicación. Las fechas publicadas abarcan 2025-11-24 a 2026-12-04; el registro no declara fecha final en estas 21 filas. No se asignaron fechas ausentes.
- El enlace «Tauler d'anuncis» de la navegación oficial abre este mismo board; no se encontró otro archivo histórico dedicado o una réplica municipal distinta expuesta desde la sede. La sede ofrece la vista pública vigente y la carga completa quedó verificada. La documentación y normativa general de la sede está enlazada desde su pie, pero no es un segundo tablón.
- El [perfil de contratante](https://place.alcasser.es/) es un servicio separado de contratación, no parte de esta captura. DOGV y BOP publican anuncios oficiales individuales del municipio, pero sus boletines generales no son tablones municipales ni archivos dedicados a Alcàsser y quedan fuera del alcance. El anuncio de planeamiento publicado en la sede sí se captura como anuncio municipal.

## Planeamiento / salida normal

- Fuente municipal verificada: [Área de Urbanismo](https://www.alcasser.es/es/pagina/area-urbanismo), que presenta el Plan General de Ordenación Urbana y enlaces oficiales a documentos de ordenación. En particular, el documento [Normas Urbanísticas actualizadas a 28/09/2026](https://www.alcasser.es/sites/www.alcasser.es/files/Normas_Urban%C3%ADsticas_actualizadas_28092026_conselleria_0.pdf) identifica en su contenido «PLA GENERAL» y «NORMES URBANÍSTIQUES». La fecha incluida en el nombre del archivo describe la actualización, no se interpreta como fecha de aprobación o publicación.
- `proyectos.enabled=true`: el adaptador produce un registro del instrumento PGOU con documentos oficiales asociados. La página también ofrece planos de ordenación estructural y pormenorizada y otros recursos de urbanismo; no se presentan como una lista de expedientes de obras. La lista consultada no aporta geometrías GIS vinculadas, coordenadas ni un feed verificable de proyectos con delimitación espacial. El registro queda con `publication_ready=false`; no se inventan coordenadas ni fechas.
- `licencias.enabled=false`: no se verificó un registro público de licencias concedidas. `schedule.enabled=false` y `geocode.jitter_missing=false`.

## Validación y límites

- Captura en vivo: `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/`, estado `ok`, 21 filas, dos clics AJAX, no truncada.
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alcasser` (2 pruebas correctas), con caso de aviso no urbanístico y paginación.
- Alcance temporal: la sede expone los anuncios visibles en su tablón; no ofrece en la vista enlazada una búsqueda/archivo histórico independiente. La captura representa el listado público completo que respondió durante esta lectura, no una recuperación retrospectiva de anuncios retirados.
