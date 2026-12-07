# Carcastillo — INE 31067

Verificación en vivo: 2026-12-06. La captura positiva del tablón se hizo con el
lector compartido de Gestiona; los dos registros quedaron pendientes de
clasificación. El directorio local `evidence/` conserva `anuncios.jsonl` y
`anuncios_state.json` de esa ejecución.

## Fuentes oficiales comprobadas

- [Tablón electrónico municipal](https://carcastillo.sedelectronica.es/board/) — HTTP 200; es el tablón público Gestiona enlazado desde la sede. Una página listada y consultada; el lector siguió 0 llamadas «Mostrar más» en esta lectura. Resultado: 2 avisos, `truncated: false` y `complete: true`.
- [Sede electrónica](https://carcastillo.sedelectronica.es/info.0) — el índice de búsqueda identifica el tablón municipal; la ruta `/info.0` dio una redirección circular durante la comprobación directa. La ruta pública funcional del tablón es `/board/`.
- [Página municipal sobre sede electrónica](https://www.carcastillo.es/inicio-carcastillo/sede-electronica/) — HTTP 200. Revisados sus enlaces: dirige al portal de transparencia y a páginas de actas, ordenanzas, cuentas y presupuestos; no presenta un listado alternativo o archivo general de anuncios.
- [Portal de transparencia municipal](https://www.carcastillo.es/portal-de-transparencia/) — HTTP 200. Sus enlaces revisados corresponden a transparencia, actas, ordenanzas, cuentas y presupuestos; no ofrece un tablón municipal separado.
- [Transparencia de la sede](https://carcastillo.sedelectronica.es/transparency) — HTTP 200; página de transparencia distinta del tablón, sin un archivo de anuncios expuestos.

## Captura y campos

El manifest fija `anuncios.enabled: true` y la URL oficial `https://carcastillo.sedelectronica.es/board/`; se usa `municipio.gestiona_board.read_board` sin filtros por materia, categoría ni fecha. La lista vigente contiene:

- `CARCASTILLO E067000-00021-2026`: publicación 2026-11-26; expediente 425/2021; procedimiento «Procedimiento Genérico»; categoría «Anuncios»; descripción «Exposición pública documento E067000-00021-2026».
- `Lista definitiva de candidatos a jurado`: publicación 2025-01-13; expediente 376/2022; procedimiento «Procedimiento Genérico»; categoría «Anuncios»; descripción «Candidatos a jurado hasta el 31 de diciembre de 2026». Es un aviso no urbanístico.

Ambos tienen identificador documental UUID y enlace público a su vista previa. La sede no expuso fecha de fin en estas filas. Se registran solo las fechas explícitas de publicación; el final de 2026 citado en la descripción del segundo aviso no se convierte en fecha de exposición.

## Cobertura y límites

Se captura la lista actual completa del tablón oficial municipal. No se encontró un archivo histórico de avisos en el tablón, ni un segundo espejo municipal de anuncios en la web municipal. La sección de transparencia y las páginas de ordenanzas/actas son fuentes de documentos temáticos, no un registro general de publicaciones. El BON/NAO general y el portal independiente de contratación no se integran como feeds municipales; el tablón sí conserva cualquier anuncio municipal de esas materias que publique la sede.

No se verificó un feed fiable de instrumentos o expedientes de planeamiento; por eso `proyectos.enabled: false`. Las licencias y la programación también quedan desactivadas; `geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_carcastillo`: 2 pruebas correctas. Cubren la extracción de un aviso no urbanístico y la lectura de filas en páginas consecutivas del tablón Gestiona.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 2 filas, 0 clics, no truncada; las 2 filas llevan `clase: pendiente`.
