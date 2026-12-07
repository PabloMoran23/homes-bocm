# Brihuega: fuentes municipales

## Anuncios

Fuente capturada: [tablón oficial de la Sede Electrónica de Brihuega](https://brihuega.sedelectronica.es/board/), plataforma Gestiona. Se configuró el lector compartido y se ejecutó `municipio.anuncios_runner.update` el 2026-12-06, con `manifest._output_dir` en `evidence/`.

- Resultado: 13 anuncios, 1 página inicial y 1 petición «Mostrar más»; `truncated=false`, `complete=true`.
- Se conservaron todos los avisos expuestos, sin filtrar por categoría. Hay categorías originales Empleo Público, Anuncios, Bandos y Presupuesto; procedimientos Selecciones de Personal y Provisiones de Puestos, Procedimiento Genérico, Seguridad Pública y Elaboración y Aprobación del Presupuesto.
- Campos documentados por la sede incluyen título, descripción, expediente, procedimiento, categoría, fecha de publicación y enlace de vista previa al documento. En esta lectura las fechas abarcan 2025-02-12 a 2026-12-03. No se asignaron fechas no proporcionadas ni coordenadas.
- La captura íntegra y el estado del lector quedaron en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Se localizó también el [archivo de anuncios del sitio municipal](https://brihuega.es/anuncios/), con entradas municipales fechadas y enlaces a cada publicación. La página es un archivo editorial de entradas (incluye convocatorias, empleo y bandos) y no un segundo tablón jurídico con catálogo o estado de exposición; se conserva como enlace útil, pero no sustituye al tablón Gestiona ni se mezcla con él. La sección [Actas / Convocatorias](https://brihuega.es/actas-convocatorias/) es otra sección de información municipal, no otro tablón de edictos. No se incluyó el [BOP general de Guadalajara](https://boletin.dguadalajara.es/) ni una plataforma de contratación separada: no son feeds dedicados del tablón municipal.

## Planeamiento y licencias

No se verificó un inventario municipal abierto, vigente y completo de expedientes de planeamiento; por ello `proyectos.enabled=false`. La [sede municipal](https://brihuega.sedelectronica.es/) publica anuncios del término urbanístico cuando se exponen, y esos anuncios sí quedan en la captura general. Las referencias de planeamiento en el [DOCM](https://docm.jccm.es/) pertenecen al boletín autonómico y no constituyen un feed municipal de proyectos. No se verificó un registro público fiable de licencias concedidas, así que `licencias.enabled=false`.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_brihuega` ejecutó 2 pruebas: conserva un bando no urbanístico y sigue una página adicional del lector hasta el cierre del paginador.
