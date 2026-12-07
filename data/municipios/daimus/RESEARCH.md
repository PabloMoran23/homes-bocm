# Daimús: fuentes municipales

## Tablón de anuncios

- Fuente municipal oficial consultada: [Tablón de anuncios de la sede electrónica](https://ajuntamentdaimus.sedelectronica.es/board/).
- El manifest configura `anuncios.enabled: true` y esa URL oficial. Es una sede Gestiona, por lo que `municipio.anuncios_runner.update` usa el lector común `municipio.gestiona_board.read_board`; la captura no filtra por tema, categoría ni fecha.
- La página pública actual del tablón respondió correctamente y expuso nueve filas con UUID de documento. El HTML no ofrece control «Mostrar más», por lo que solo se visitó una página durante la captura en vivo. El lector compartido sigue el control AJAX de Wicket cuando existe; el test local verifica la unión de dos páginas.
- La portada `/info.0` de la sede no se pudo verificar: en la comprobación devolvió un bucle de redirecciones HTTP 302. El tablón directo sí fue accesible. No se halló en el tablón un enlace a archivo histórico ni un espejo dedicado en la Diputación; la ausencia de un archivo separado no permite afirmar que el listado vigente contenga publicaciones retiradas.
- La sede enlaza un [Perfil de contratante](https://ajuntamentdaimus.sedelectronica.es/contractor-profile-list), servicio de contratación separado; no es un archivo ni un tablón municipal y queda fuera de esta captura. Tampoco se incorporó el BOP de Valencia general, que es un boletín provincial no dedicado al tablón municipal.

## Captura en vivo

Ejecutada el 2026-12-05 con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`, llamando `municipio.anuncios_runner.update` y asignando `manifest._output_dir` a `evidence/`. Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

- Resultado: `status=ok`, 9 anuncios, 0 clics AJAX, `truncated=false` y `complete=true` para el listado público que expuso el tablón en esa lectura.
- Páginas solicitadas en vivo: una, `https://ajuntamentdaimus.sedelectronica.es/board/`. No hubo páginas de continuación. La prueba determinista visita dos páginas.
- Todos los nueve registros incluyen título, URL de previsualización con UUID documental, expediente, descripción, procedimiento, categoría y fecha de publicación documentada. Siete llevan fecha `2026-11-30` y dos `2023-11-10`. No se publicaba fecha de fin; queda ausente, sin inferirla.
- Hay avisos de varios temas en la muestra vigente, incluidas becas/subvenciones y ordenanzas; se conservaron todas las filas, sin filtro temático. Los identificadores son hashes estables con prefijo `gestiona-`, basados en la identidad del host Gestiona y el UUID del documento.
- `municipio/test_daimus.py` prueba un aviso no urbanístico y paginación exitosa. También inyecta un fallo de red en una página posterior y verifica que el lector compartido conserva las filas ya leídas y marca `truncated=true`. En el lector actual, los errores de red esperados (`OSError`/`PortalReadError`) en páginas posteriores se convierten en resultado parcial; la captura en vivo no tuvo fallos ni límites.

## Planeamiento y proyectos

No se verificó un feed municipal fiable de proyectos o actuaciones urbanísticas con expedientes que permita alimentar el flujo normal de proyectos. La información general y formularios municipales no constituyen tal inventario. Por ello `proyectos.enabled: false`; no se generan proyectos a partir de menciones generales o documentos informativos. El [Registro Autonómico de Instrumentos de Planeamiento Urbanístico de la Generalitat](https://politicaterritorial.gva.es/es/web/urbanismo/registro-autonomico-de-instrumentos-de-planeamiento-urbanistico) y el [portal municipal de gestiones](https://www.ajuntamentdaimus.com/es/gestiones-administrativas/) son enlaces útiles de consulta, pero no se verificó en ellos un feed utilizable de proyectos para esta captura. Licencias y agenda siguen desactivadas; `geocode.jitter_missing` permanece en `false`.
