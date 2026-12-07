# San Felices de Buelna: fuentes y captura

## Tablón oficial

- Tablón público Gestiona: <https://sanfelicesdebuelna.sedelectronica.es/board/>.
- Página de inicio y acceso municipal a la sede: <https://sanfelicesdebuelna.sedelectronica.es/info.0>.
- Web oficial del Ayuntamiento: <https://sanfelicesdebuelna.es/>.
- La sede municipal identifica su tablón de anuncios en la portada y los documentos publicados enlazan a `preview-document/<UUID>` en el mismo host. El tablón usa el paginador «Mostrar más» de Gestiona; se configura el lector compartido, sin filtros por materia, categoría o fecha.
- La captura cubre el tablón público municipal y cualquier categoría alojada en él. La portada del sitio también ofrece actualidad municipal, pero no se presenta como tablón/gazeta oficial; no se incorporó como feed de noticias. El BOC de Cantabria y la Plataforma de Contratación del Sector Público son publicaciones/servicios generales independientes, no réplicas dedicadas del tablón municipal, por lo que quedan fuera de esta captura. Son útiles para consulta: <https://boc.cantabria.es/> y <https://contrataciondelestado.es/>.
- No se encontró un archivo histórico público separado en el tablón. La lista pública actual sí conserva anuncios con fechas antiguas; el lector obtiene todas las filas que expone la lista, sin aplicar corte temporal.

## Captura de verificación

Lectura realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/` y la URL oficial anterior.

- Resultado: `status=ok`, 16 anuncios, 1 petición «Mostrar más», `truncated=false` y `complete=true`.
- Páginas: portada del tablón (10 filas) y una respuesta AJAX adicional (6 anuncios nuevos). Total deduplicado: 16 IDs estables de Gestiona; no se detectó fallo ni límite.
- Campos expuestos: título, URL de previsualización del documento, expediente, procedimiento, categoría original, descripción y fecha de publicación. La fecha fin no aparece en las filas revisadas. No se inventaron fechas ni se descargaron documentos autenticados.
- Categorías originales: Anuncios (11), Bandos (3), Ayudas y Subvenciones (1), Empleo Público (1). Procedimientos: Procedimiento Genérico (6), Subvenciones Solicitadas a Otra Administración (5), Elecciones (3), Colaboración y Delegación de la Gestión Recaudatoria (1), Selección de Personal y Provisión de Puestos (1).
- Las fechas de publicación explícitas abarcan 2018-07-30 a 2026-12-01; 14 de los 16 registros tienen fecha. La captura incluye empleo, bandos, ayudas, anuncios electorales y avisos generales; no hay filtrado por clase.
- Evidencia local: `evidence/board-first-page.html` conserva el HTML público de portada; `evidence/anuncios.jsonl` contiene las 16 filas emitidas por el runner, marcadas `pendiente`; `evidence/anuncios_state.json` conserva el estado de la lectura completa.

## Planeamiento y otras fuentes

Se revisó la web oficial y el catálogo público de la sede. No se verificó un inventario municipal independiente, completo y estable de proyectos o instrumentos de planeamiento; por eso `proyectos.enabled=false`. Los avisos urbanísticos que se publiquen en el tablón general quedan incluidos en anuncios, pero no se convierten en un feed de proyectos. No se verificó un registro público completo de licencias; `licencias.enabled=false`. También quedan desactivados `schedule` y la perturbación de geocodificación de datos ausentes.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_san_felices_de_buelna` pasó: 2 pruebas. Cubren la extracción de un aviso de empleo (no urbanismo), sus metadatos/URL y la lectura de un tablón simulado de dos páginas.
