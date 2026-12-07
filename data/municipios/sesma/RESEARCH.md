# Sesma — investigación de fuentes

## Tablón municipal

- Fuente principal: [Tablón de anuncios de la sede electrónica de Sesma](https://aytosesma.sedelectronica.es/board/), plataforma Gestiona. Se accede de forma pública y de solo lectura.
- La página del tablón lista documentos municipales de categorías diversas. La primera página observada incluye convocatorias de órganos de gobierno y bandos sobre valores registrales, lo que confirma que el feed no se limita a urbanismo.
- El tablón oficial de Sesma en Gestiona es la lista municipal aplicable y se lee completo con el lector compartido, que sigue las llamadas «Mostrar más» con la sesión/cookie correspondiente. No se encontró una réplica oficial municipal adicional. La sede también enlaza al [Perfil de contratante de Navarra](https://portalcontratacion.navarra.es/); es un servicio de contratación separado y no se incorpora al tablón municipal.
- La [sede electrónica de Sesma](https://aytosesma.sedelectronica.es/info.0) enlaza al tablón. El sitio municipal [aytosesma.es](https://www.aytosesma.es/) publica páginas y documentos institucionales, pero no se verificó un archivo/listado de anuncios alternativo, completo y estructurado.

## Captura de verificación

- Captura en vivo realizada por `municipio.anuncios_runner.update` el 2026-12-06 a las 16:54 UTC; archivos de evidencia en `evidence/` (`anuncios.jsonl`, `anuncios_state.json`, `capture-summary.json`).
- Feed leído: `https://aytosesma.sedelectronica.es/board/` (Gestiona).
- Páginas: 2 (página inicial y 1 respuesta «Mostrar más»); 1 clic, 11 anuncios y lectura completa (`truncated: false`). No hubo páginas fallidas ni límite alcanzado.
- Metadatos de los 11 avisos: todos tienen título, expediente, procedimiento, categoría, descripción, fecha de publicación y URL de documento. Categorías originales: 9 «Anuncios» y 2 «Bandos». Hay 8 expedientes y 4 procedimientos distintos. La fuente no publicó fecha de fin para ninguno.
- Fechas de publicación observadas (ISO): 2023-07-21, 2023-07-26, 2023-07-31, 2023-08-10, 2023-09-05, 2023-10-03, 2026-01-22, 2026-11-06, 2026-11-17, 2026-11-30 y 2026-12-01.
- La cobertura refleja los 11 avisos vigentes expuestos en el tablón al momento de la captura. No incluye el BON general ni el servicio de contratación independiente. No se observó una brecha de acceso o paginación en la captura.

## Planeamiento y otros feeds

- El [Gobierno de Navarra ofrece información de urbanismo y planeamiento](https://gobiernoabierto.navarra.es/es/transparencia/informacion-materia-urbanismo), incluida la consulta del Sistema de Información Urbanística de Navarra. No se verificó allí un feed de expedientes municipales recientes que pueda convertirse en publicaciones del Ayuntamiento de Sesma; por ello `proyectos.enabled: false`.
- No se ha confirmado un registro público municipal de licencias ni un calendario municipal fiable; las licencias y el calendario quedan desactivados. La geocodificación no debe desplazar coordenadas ausentes.
