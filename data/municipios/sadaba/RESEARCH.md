# Sádaba — fuentes y cobertura

## Tablón municipal

- Fuente oficial consultada: [Tablón de anuncios de la Sede Electrónica de Sádaba](https://sadaba.sedelectronica.es/board/).
- La sede identifica el servicio como «Tablón de anuncios» y publica cada registro como documento de `sadaba.sedelectronica.es/preview-document/<UUID>`. El portal es Gestiona; el manifest configura `anuncios.enabled: true` y esa URL oficial, por lo que la captura usa el lector compartido `municipio.gestiona_board`.
- Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `_output_dir` dirigido a `evidence/`. Resultado: 11 anuncios, 1 página inicial visitada, 0 clics de paginación, `truncated: false` y `complete: true`. Se guardaron `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- La página inicial mostró 11 filas de documento. El HTML no ofreció control «Mostrar más» ni otro paginador, y el lector devolvió el listado entero de esa vista. Por ello, páginas visitadas: 1. El tablón público inspeccionado no presentó un archivo de anuncios retirados ni un filtro de archivo. La captura cubre los avisos expuestos actualmente; no se atribuye cobertura histórica a la sede.
- El registro ofrece título, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de documento. Fechas explícitas observadas: 2024-12-30 a 2026-11-26; se normalizaron a ISO. No había fecha de fin en las filas visibles. El lector conserva los campos y las categorías/procedimientos originales, y genera IDs `gestiona-` estables basados en la sede y el UUID del documento. Los 11 registros quedan `clase: pendiente`.
- La muestra incluye materias diversas; en particular, empleo público (bolsas de Ludoteca y Punto de Información Joven) y un bando sobre la elección de Juez de Paz, además de modificaciones presupuestarias. No se aplican filtros de asunto, categoría o fecha.
- Única discrepancia de metadatos observada: el documento con título «Anuncio Aprobación Inicial Modificación Presupuestaria 16/2026» presenta descripción «…15/2026». Se preservan ambos textos tal como los publicó la fila, sin corregirlos.

## Otras fuentes oficiales y límites

- La portada oficial de la sede ([Inicio](https://sadaba.sedelectronica.es/info.0)) enlaza el tablón y un [Portal de transparencia](https://sadaba.sedelectronica.es/transparency), con secciones temáticas, incluida «Urbanismo y Vivienda», y «Archivo». Son áreas de transparencia/documentación, no otro tablón municipal identificado; no se mezclan con el listado de anuncios.
- El [Boletín Oficial de la Provincia de Zaragoza (BOPZ)](https://bop.dpz.es/) publica contenido provincial y reproduce algunos anuncios de Sádaba. Es un boletín general, no un espejo municipal dedicado. Queda fuera del alcance conforme a la delimitación de fuentes del proyecto. La sede ya expone documentos relativos a publicaciones del BOPZ como anuncios propios cuando corresponde.
- No se identificó un espejo municipal dedicado adicional alojado por la Diputación ni un archivo oficial del tablón en la interfaz pública revisada. No se incorpora la Plataforma de Contratación como feed separado.
- No se verificó un feed municipal fiable y estructurado de planeamiento; `proyectos.enabled: false`. Esta decisión no afecta a la captura universal del tablón, donde entran también los anuncios urbanísticos que se publiquen. `licencias.enabled` y `schedule.enabled` permanecen en `false`; `geocode.jitter_missing` en `false`.

## Validación

- Comando: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sadaba`.
- Resultado: 1 test correcto. El test usa una respuesta simulada de dos páginas y verifica que se reúnen ambos registros, incluidos sus metadatos de un aviso no urbanístico, y que las fechas/enlaces se parsean sin alterar la categoría ni el procedimiento.
- Captura real: 11 filas en `evidence/anuncios.jsonl`; estado `complete: true`, sin truncamiento.
