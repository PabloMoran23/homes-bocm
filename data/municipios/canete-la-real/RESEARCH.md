# Cañete la Real — investigación de fuentes

## Tablón oficial y captura

- Tablón municipal de la sede electrónica Gestiona: <https://canetelareal.sedelectronica.es/board/>.
- Inicio de la sede, desde donde se identifica el enlace al tablón: <https://canetelareal.sedelectronica.es/info.0>.
- La lectura pública de `/board/` devolvió HTTP 200 y páginas HTML de Gestiona. El lector compartido recorrió la página inicial y realizó un clic Wicket en «Mostrar más»; la respuesta confirmó que no quedaban más filas. Captura en esta ejecución: **10 anuncios, 1 clic, `truncated=false`**.
- Se conserva la respuesta HTML inicial en `evidence/canete-la-real-board.html`; la salida local del runner (`anuncios.jsonl` y `anuncios_state.json`) está en el mismo directorio de evidencia.
- El listado ofrece título/documento, expediente, procedimiento, categoría, descripción, fecha de publicación y enlace de vista previa del documento. Las fechas presentes en las 10 filas capturadas van de 2015-12-18 a 2026-11-18; no se publica fecha de fin en las filas revisadas. Categorías originales: Anuncios (5), Empleo Público (3), Ordenanzas y reglamentos (1) y Bandos (1). Procedimientos: BOLSAS DE TRABAJO GENERAL (3), Elecciones (2), Padrón Municipal de Habitantes (1), Acceso a la Información Pública (1), Procedimiento Genérico (1), Aprobación o Modificación de Ordenanza Fiscal Reguladora (1) y DECRETOS LIBRES 2015 (1). Los nuevos registros quedan como `pendiente` para clasificación posterior.
- Se incluyeron todas las materias. Entre las filas observadas había padrón/electores, acceso a información pública sobre concesión de aguas, vías pecuarias, información electoral, empleo, ordenanzas y bandos; no hay filtro por categoría, palabras o antigüedad.
- No se identificó un archivo histórico público adicional del tablón en la sede: la vista examinada expone el tablón de anuncios vigente. La página de inicio del ayuntamiento enlaza a la sede como acceso oficial. No se encontró una réplica municipal dedicada con avisos adicionales.
- La web municipal también publica documentos y publicaciones relacionadas con planeamiento, por ejemplo <https://canetelareal.es/wp-content/uploads/2025/01/MP-PGOU-DE-CANETE-LA-REAL_Aprob-Inicial_DILIGENCIADO-PARA-PUBLICACION.pdf>. No se verificó un inventario/archivo municipal exhaustivo de expedientes de proyectos; por eso `proyectos.enabled=false`. Los anuncios de planeamiento que aparecen en el tablón sí se capturan.
- El BOP de Málaga y servicios provinciales/de contratación no se agregan: no se verificó que sean espejos dedicados del tablón municipal. Pueden resultar útiles para seguimiento complementario, pero quedan fuera del alcance de esta captura.

## Limitaciones

La captura representa los avisos que el tablón público muestra en el momento de la lectura; no se ha verificado un archivo de avisos retirados. La lectura en vivo de esta ejecución terminó sin errores ni límite alcanzado.
