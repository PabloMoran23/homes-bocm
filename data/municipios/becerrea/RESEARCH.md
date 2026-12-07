# Becerreá: fuentes oficiales y cobertura

Verificado el 2026-12-06 mediante lectura pública, sin autenticación ni escrituras.

## Anuncios

- Fuente principal: [Taboleiro de anuncios de la sede electrónica](https://concellodebecerrea.sedelectronica.gal/board/), plataforma Gestiona. Se consultó también la portada oficial [Sede Electrónica de Becerreá](https://concellodebecerrea.sedelectronica.gal/info.0), que enlaza el mismo taboleiro y ofrece “Máis publicacións”. El enlace lleva al listado completo, no a una fuente distinta.
- Lector: lector compartido Gestiona. Una lectura en vivo solicitó el listado `/board/`; encontró 9 documentos únicos en la página, 0 clics de paginación y sin marcador “Mostrar máis” en la lista completa. Estado: `complete=true`, `truncated=false`.
- Captura guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Todos los registros llevan categoría original `Anuncios`; el procedimiento, expediente, descripción y fecha se guardan cuando aparecen. Se capturaron 9 anuncios, con fecha de publicación documentada entre 2025-01-01 y 2026-11-23. Ningún registro de la fuente mostró fecha final. Las fechas publicadas por el parser están en ISO 8601 (`YYYY-MM-DD`). Los documentos tienen enlaces oficiales `preview-document`.
- La captura incluye materias fiscales, vivienda pública, hostelería y jurados, lo que confirma que no se filtra por tema. La página de anuncios consultada no expone una búsqueda histórica ni paginación adicional; no se encontró un archivo histórico oficial de anuncios separado. No se consultó el BOP de Lugo como fuente de captura: es el boletín provincial general, no un espejo municipal dedicado. El perfil de contratante aparece como servicio separado y queda fuera de este tablero.

## Planeamiento / salida normal de proyectos

- Feed oficial y estructurado: [Inventario de Urbanismo SIOTUGA de la Xunta de Galicia](https://siotuga.xunta.gal/siotuga/urb). Para el código INE `27006`, muestra “Normas subsidiarias de planeamento”, fecha `1995-04-28` y estado “Planeamento xeral non adaptado á LOUG”. El inventario municipal enlazado es [SIOTUGA, INE 27006](https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27006).
- El adaptador conserva ese registro como proyecto/feed de planeamiento; la fecha se representa como fecha de aprobación según la tabla. No se inventan documentos ni geometrías. La ficha de inventario no vincula geometría al registro.
- Referencia útil adicional: [PXOM de Becerreá en el portal municipal becerrea.net](https://www.becerrea.net/portal/pxom), que ofrece material de plan, pero no se usa como feed de anuncios ni se ha automatizado por no exponer en la inspección un inventario estructurado más fiable que SIOTUGA.

## Ajustes y validación

- `anuncios.enabled=true` y URL oficial exacta `/board/`; se usa el lector compartido Gestiona.
- `codigo_ine=27006`, provincia Lugo, comunidad autónoma Galicia; licencias y agenda desactivadas; `geocode.jitter_missing=false`.
- `python -m unittest municipio.test_becerrea` pasó 2 pruebas, incluido el recorrido de anuncios Gestiona con páginas múltiples y el registro SIOTUGA.
- Captura local ejecutada con `municipio.anuncios_runner.update` y `manifest._output_dir=evidence/`: 9 avisos, lectura completa.
