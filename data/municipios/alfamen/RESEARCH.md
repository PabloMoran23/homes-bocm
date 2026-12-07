# Alfamén: fuentes y captura

## Tablón municipal

- Fuente oficial consultada: [Tablón de anuncios de la sede electrónica](https://alfamen.sedelectronica.es/board/).
- La sede está alojada en Gestiona (`alfamen.sedelectronica.es`). El manifest configura `anuncios.enabled: true` y esa URL; la lectura usa `municipio.gestiona_board.read_board` sin filtros por tema, categoría o fecha.
- Enlace a la portada oficial de la sede: https://alfamen.sedelectronica.es/info.0. En ella se enlaza el tablón y un [portal municipal de transparencia](https://alfamen.cumpletransparencia.es/).
- El listado es una página pública con ocho avisos. El lector comprobó que no hay control «Mostrar más» en la respuesta actual: se visitó una página, `clicks: 0`, ocho IDs distintos y `truncated: false` (`complete: true`). No se encontró una página pública de archivo del tablón en la sede o en sus enlaces públicos. La captura refleja el tablón vigente, no un histórico de avisos retirados.
- Los ocho registros conservan categoría `Anuncios`, procedimiento `Procedimiento Genérico`, expediente, descripción y enlace oficial de previsualización. Fechas de publicación expresas: cuatro el `2026-12-02`, tres el `2026-11-09` y uno el `2024-12-26`. No hay columna de fecha de fin en el listado; la descripción de la lista de jurados menciona exposición hasta el `2026-12-31`, que permanece documentada en el texto original.
- La captura incluye todos los temas que aparecen, incluidos los resultados electorales (no urbanismo), los padrones de guardería/gimnasio/agua y la lista de jurados. No se consultó ni agregó el BOPZ general ni un servicio separado de contratación: no forman parte del tablón municipal.
- Captura local de `municipio.anuncios_runner.update`: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, obtenida el `2026-12-06`. Resultado: 8 avisos, 0 páginas AJAX adicionales, completa, todos `clase: pendiente`.

## Planeamiento y proyectos

- Se revisaron las páginas oficiales de [Ordenación del Territorio y Medio Ambiente](https://alfamen.cumpletransparencia.es/Alfamen/Ordenacion), [Plan General de Ordenación Urbana](https://alfamen.cumpletransparencia.es/Alfamen/Ordenacion/planes-de-ordenacion-urbana-y-publicacion-del-plan-general-d) y [Modificaciones al PGOU y planes parciales](https://alfamen.cumpletransparencia.es/Alfamen/Ordenacion/planes-de-ordenacion-urbana-y-modificaciones-al-pgou-y-plane). La transparencia municipal remite al Archivo de Planeamiento del Gobierno de Aragón para los documentos del PGOU y sus modificaciones, pero no ofrece un feed municipal de expedientes de proyectos en curso. El apartado oficial de convenios y actuaciones urbanísticas en ejecución declara que actualmente no dispone de esa información.
- El [Archivo de Planeamiento de Aragón](https://idearagon.aragon.es/SIUa/archivo) es una fuente de consulta de instrumentos urbanísticos, no un feed municipal estructurado de obras o proyectos activos. Por ello `proyectos.enabled: false`; no se fabrican registros a partir de planes estáticos. La captura de anuncios sigue incluyendo los avisos municipales de planeamiento que publique el tablón.
- Licencias y calendario quedan desactivados: no se verificó un registro público de licencias concedidas ni un calendario municipal fiable.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alfamen` pasa tres pruebas deterministas. Cubren la configuración, un aviso ajeno al urbanismo, conservación de metadatos/fechas y paginación simulada del lector compartido.
