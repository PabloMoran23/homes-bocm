# Laguna de Negrillos

## Fuentes de anuncios

- Tablón electrónico oficial Gestiona: <https://lagunadenegrillos.sedelectronica.es/board/>. Consultado el 2026-12-06 mediante lector Gestiona compartido. La sede principal es accesible y la respuesta anuncia 3 avisos visibles; no presenta control de paginación en la captura. El sitio oficial del ayuntamiento enlaza este tablón desde <https://www.aytolagunadenegrillos.es/tablon/> y desde su mapa web. No se encontró un archivo histórico del tablón dentro de las páginas públicas expuestas.
- Enlace municipal útil: el ayuntamiento presenta además su canal de comunicaciones Laguna de Negrillos Informa en <https://www.bandomovil.com/lagunadenegrillos>. Es un flujo general de noticias y comunicaciones, no una réplica del tablón de edictos; no se mezcla en este conjunto oficial de edictos.
- Fuera de alcance: el BOP de León y la plataforma de contratación estatal son feeds generales independientes, no espejos dedicados del tablón municipal.

## Captura de anuncios

Captura en vivo solicitada por lote el 2026-12-06 con `municipio.anuncios_runner.update`; manifiesto dirigido a `evidence/`. Resultado: 3 avisos, 0 clics de paginación, `truncated=false`. Categorías fuente visibles: `Anuncios` (1) y `Empleo Público` (2); procedimientos: `Contrataciones Patrimoniales` (1) y `Selecciones de Personal y Provisiones de Puestos` (2). La captura conserva títulos, categorías, procedimiento, descripción, expediente, enlaces oficiales y fechas documentadas: 2026-11-29, 2026-05-19 y 2026-05-13. Se preserva la respuesta original del tablón y los JSON de captura en el directorio de evidencia del lote.

## Planeamiento / proyectos

- Archivo municipal en el portal de Normativa Urbanística: <https://www.aytolagunadenegrillos.es/ayuntamiento/normativa-municipal/urbanismo/>. Publica documentos de las NN.SS. y enlaza expresamente el archivo oficial PLAU de Castilla y León.
- Feed municipal oficial PLAU: <https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=088>. Captura consultada el 2026-12-06: NN.SS. de Planeamiento Municipal (publicación 2002-10-03, acuerdo 2001-11-05) y Modificación Puntual A (publicación 2010-02-10, acuerdo 2009-09-18). La ficha PLAU proporciona acceso a los documentos de cada entrada.
- La consulta oficial de planeamiento en información pública también está enlazada desde la página municipal: <https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&provincia=24&municipio=088>. En la comprobación no mostraba expedientes de Laguna de Negrillos. El listado histórico/vigente es la base fiable para conservar el feed de proyectos; no contiene geometrías de proyectos.

## Cobertura y pruebas

No se observaron errores ni páginas fallidas en las fuentes implementadas. Los tests deterministas cubren un anuncio de empleo (no urbanismo), paginación AJAX del lector Gestiona y fechas/enlaces del feed de planeamiento. La cobertura de anuncios corresponde al tablón actual expuesto, no a un archivo histórico no publicado por la sede.
