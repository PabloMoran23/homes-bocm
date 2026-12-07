# Investigación de fuentes: Almáchar

## Tablón municipal

- Fuente capturada: [Tablón de anuncios de la sede electrónica del Ayuntamiento de Almáchar](https://sede.malaga.es/almachar/tablon-de-anuncios/). Es una sede dedicada a Almáchar, alojada por la Diputación Provincial de Málaga; entra en el alcance municipal aunque el host sea provincial.
- El listado público contiene fecha, título, unidad tramitadora y descripción, más el control «Ver». Este control consulta `obtener_docs.php` con el identificador y token público de la fila. El adaptador conserva los nombres de archivo, el título del documento, su fecha explícita y el endpoint oficial de descarga asociado. La descarga se sirve mediante el flujo de formulario de la sede, por lo que el endpoint de descarga requiere el token de documento de esa sesión.
- Consulta en vivo: una página, 9 avisos, 0 páginas adicionales, 9 documentos asociados, `truncated=false`. El HTML no ofrece enlaces de paginación, controles de archivo ni un archivo público del tablón. Por ello la captura representa todos los avisos expuestos actualmente en el listado; no se atribuye cobertura de anuncios retirados que la sede ya no muestra.
- Fechas de publicación observadas, descendentes: 2026-12-03; 2026-11-19 (2); 2026-10-01; 2025-10-22; 2025-09-23; 2023-06-28; 2022-09-13; 2021-12-03. Las fechas se convierten del campo «Fecha» del listado. Las fechas documentales se conservan dentro de `adjuntos` cuando el detalle las publica.
- Metadatos de origen disponibles: título, descripción, unidad tramitadora (conservada como `procedimiento`), identificador del anuncio, título/nombre de archivo y fecha del documento. La fuente no muestra categoría de anuncio ni número de expediente en la lista pública; no se inventan.
- Cobertura de contenido: sin filtros por tema; el resultado incluye, entre otros, un aviso de bolsa de empleo, anuncios fiscales, información electoral y una modificación de órganos para contratación. Los 9 registros se escriben como pendientes de clasificación.
- No se añade el BOP general de Málaga ni un servicio independiente de contratación como feed del tablón. Son fuentes distintas, no espejos dedicados del tablón municipal. El [BOP de Málaga](https://www.bopmalaga.es/) puede ser útil para consultar publicaciones provinciales vinculadas a Almáchar, fuera de esta captura.

## Planeamiento

- Documento urbanístico oficial: [Plan General de Ordenación Urbanística de Almáchar, archivo de la Diputación de Málaga](https://static.malaga.es/municipios/subidas/archivos/5/3/arc_47235.pdf). El archivo expone además documentación del plan, incluida la [memoria informativa](https://static.malaga.es/municipios/subidas/descargas/archivos/6/3/47236/amr--ai-memoria-informativa.pdf).
- Se conserva el PGOU como salida normal de proyectos (`proyectos.enabled=true`), sin fecha inferida ni geometría. La fuente es un documento oficial de planeamiento, no un feed de expedientes de planeamiento activos; no se encontró un inventario municipal fiable de proyectos actuales en las páginas oficiales revisadas.
- La [información pública SITUA/VITUA de la Junta de Andalucía](https://www.juntadeandalucia.es/organismos/viviendajuventudyordenaciondelterritorio/areas/urbanismo/situa.html) permite consultar instrumentos y documentación urbanística regional, como referencia complementaria. No se usa como captura de anuncios municipales.

## Ejecución local

- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_almachar` (4 pruebas, correctas), incluidos un aviso no urbanístico y recorrido/deduplicación de páginas.
- Captura en vivo mediante `municipio.anuncios_runner.update`, con `manifest._output_dir = evidence/`: 9 filas, estado completo, 0 páginas adicionales. Evidencia: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Licencias y calendario quedan desactivados; jitter de geocodificación desactivado.
