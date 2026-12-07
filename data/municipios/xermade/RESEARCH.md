# Xermade — INE 27021

Verificación en vivo y captura: 2026-12-06.

## Tablón oficial y alcance

- [Taboleiro de anuncios da sede electrónica](https://concelloxermade.sedelectronica.es/board/): sede municipal Gestiona, HTTP 200. La portada del [sitio municipal](https://www.xermade.org/) enlaza este tablón en «Taboleiro de anuncios»; la propia sede lo identifica como «Taboleiro de anuncios».
- El lector compartido Gestiona recorrió la página inicial y pulsó «Mostrar máis» tres veces: **67 avisos**, 0 duplicados, resultado `truncated: false` y estado `complete: true`. Se guardó la respuesta HTML pública inicial en `evidence/xermade-board-first-page.html`; la captura está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- La captura incluye publicaciones municipales de toda clase, entre ellas anuncios BOP y de presupuesto, órganos de gobierno, ayudas/subvenciones, empleo público, ordenanzas/reglamentos y bandos. No se aplican filtros de tema, tipo ni antigüedad.
- Categorías publicadas (conteos): Ordenanzas e regulamentos 31; Anuncios 21; Emprego Público 8; Órganos de goberno 2; Axudas e Subvencións 2; Orzamento 2; Bandos 1.
- Las 67 filas tenían fecha de publicación explícita (39 fechas distintas), entre 2010-11-25 y 2026-12-04. Ninguna ofrecía fecha de fin. Las 67 tenían expediente, procedimiento, categoría, ID documental y URL de vista previa; 66 tenían descripción. El lector conserva los valores de categoría y procedimiento originales y el pipeline marca la clasificación como `pendiente`.
- La página del tablón no ofrece enlace identificado a un archivo histórico separado. La portada del tablón, incluida toda la lista que expone y sus páginas «Mostrar máis», es la cobertura implementada. No se observó un error de acceso ni una página fallida.

## Otras fuentes oficiales revisadas

- El enlace municipal «Taboleiro de anuncios» lleva a la sede anterior. La ruta histórica `/taboleiro-de-anuncios/` del sitio web actualmente redirige a la portada y no ofrece una lista documental adicional.
- [Proxectos](https://www.xermade.org/proxectos/) enumera proyectos de obras y programas de financiación, pero no presenta expedientes de planeamiento ni un feed verificable de aprobaciones urbanísticas. Por ello `proyectos.enabled: false`; no se confunde ese contenido divulgativo con publicaciones del tablón.
- La [página municipal de ordenanzas](https://www.xermade.org/ordenanzas-municipais/) es informativa; las ordenanzas publicadas en el tablón quedan capturadas allí. El [perfil de contratante](https://concelloxermade.sedelectronica.es/contractor-profile-list) es un servicio de contratación separado, no se incorporó a la captura. El BOP Lugo general tampoco se usa como feed municipal; los anuncios municipales y sus enlaces disponibles en el tablón sí se conservan.
- No se verificó un registro público fiable de licencias concedidas. `licencias.enabled: false`. `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Pruebas y ejecución

- `python -m unittest municipio.test_xermade -v` con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`: 2 pruebas correctas. Cubren la conservación de un aviso de empleo (no urbanismo) con su categoría, fecha y URL, y la unión de avisos de dos páginas mediante «Mostrar máis».
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 67 filas, 3 clics y sin truncamiento. No se efectuaron escrituras fuera del área local.
