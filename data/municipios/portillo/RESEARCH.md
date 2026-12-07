# Portillo (47122): research de fuentes

## Anuncios oficiales

- Tablón electrónico oficial de Portillo (Gestiona): <https://portillo.sedelectronica.es/board/>. El portal de la sede confirma el contexto municipal: <https://portillo.sedelectronica.es/info.0>.
- Configurado `anuncios.enabled: true` y `anuncios.board_url` con el tablón oficial. La sede es Gestiona, por lo que la captura usa `municipio.gestiona_board.read_board`; no aplica filtros de tema, categoría ni fechas.
- Captura local en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.
- Resultado: 1 aviso, 0 llamadas «Mostrar más», `truncated: false` y `complete: true`. El registro es «Anuncio BOP Aprob. provisional modif. ordenanzas para 2027», expediente `219/2026`, procedimiento «Aprobación o Modificación de Ordenanza Fiscal Reguladora», categoría original «Anuncios», descripción «Anuncio BOP. Aprobación provisional modificación ordenanzas fiscales año 2027» y fecha de publicación 2026-11-11. El tablón expone un enlace oficial de previsualización del documento; no mostró campos adicionales de adjuntos.
- La lectura consultó la lista vigente del tablón. No se encontró una opción de archivo histórico dentro del tablón Gestiona. El sitio municipal tiene páginas de noticias y categorías, pero no se identificó un archivo separado que se presente como tablón o boletín oficial municipal. No se mezclan noticias generales con el tablón.
- Las publicaciones del Ayuntamiento que aparecen en el BOP de Valladolid o en el BOCyL son útiles como contexto, pero sus boletines generales no se capturan como fuente paralela: no son ediciones o espejos dedicados exclusivamente a Portillo. Enlace del BOP provincial: <https://bopvalladolid.sedelectronica.es/>.

## Planeamiento / salida de proyectos

- Página municipal de Urbanismo: <https://portillo.es/urbanismo/>. Enlaza el [Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León (PLAU)](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=47&municipio=122), con municipio e INE 47122 fijados. La página municipal también publica documentación de información pública de una modificación del PGOU; véase su enlace y documentos en la página de Urbanismo.
- El PLAU anunciaba 16 entradas, resultados 1–15 y 16–16, con actualización indicada como 2026-12-04. Se leyeron ambas páginas y se obtuvieron 16 registros; el inventario contiene fechas de publicación y de acuerdo cuando están publicadas, instrumentos y tipos originales, título, ID y enlaces del documento/archivos cuando existen. Fechas visibles abarcan desde 2005-11-10 hasta 2025-03-27. Dos entradas no tienen enlace de documento; se conservaron usando una identidad estable derivada de sus campos publicados.
- El inventario municipal del PLAU se usa como feed de planeamiento aunque esté alojado por la Junta: es un archivo dedicado a Portillo. Incluye históricos y conserva registros de instrumentos de planeamiento y gestión urbanística. No se limita por tema o fecha. La página PLAU no entrega geometría en las filas; no se inventan coordenadas. `publication_ready` permanece false.
- Se recorrieron 2 páginas durante la verificación del feed. La salida ordinaria de proyectos se mantiene habilitada. Licencias y agenda se mantienen deshabilitadas; jitter de geocodificación faltante permanece false.

## Cobertura y pruebas

- Tablón oficial vigente: captura completa en la lectura comprobada; sin error de acceso ni límite alcanzado.
- No se identificó otro tablón municipal o un archivo de avisos de Portillo en una diputación. El BOPVA general y las plataformas de contratación independientes quedan fuera de la captura de anuncios por no ser espejos dedicados de Portillo.
- Prueba determinista: `python -m unittest municipio.test_portillo` con el intérprete de lote. Cubre un aviso de empleo (no urbanismo) y una segunda página Wicket; valida ambos registros y la paginación.
