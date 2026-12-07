# Gibraleón (21035) — investigación de fuentes

## Tablón oficial y captura

- Tablón de anuncios de la sede electrónica municipal: <https://gibraleon.sedelectronica.es/board/>.
- La portada oficial repite los avisos más recientes del mismo tablón; no es una lista o archivo distinto: <https://gibraleon.sedelectronica.es/info.0>.
- La sede identifica el sitio como esPublico Gestiona. Se configura `anuncios.enabled: true` y `anuncios.board_url` y se usa el lector común, que pulsa «Mostrar más» y no filtra por tema, categoría ni fecha.
- Lectura en vivo de `municipio.anuncios_runner.update`: 24 anuncios únicos, 2 pulsaciones/páginas adicionales, `truncated: false` (captura completa). Se visitó la portada `/board/` y las dos páginas AJAX siguientes; no hubo fallos ni límites.
- Categorías originales observadas: Empleo Público (16), Bandos (3), Presupuesto (2), Órganos de gobierno (2) y Anuncios (1). Hay expedientes, procedimientos, categorías y descripciones en las filas. Las fechas de publicación explícitas abarcan del 2026-06-10 al 2026-12-04; no se mostró fecha de fin en las 24 filas. El lector conserva enlace al documento/preview de cada fila.
- La captura de anuncios es el conjunto vigente expuesto por el tablón al ejecutar la lectura. No se encontró una vista de archivo histórico de avisos expirados en el tablón público; la portada tampoco ofrece una lista adicional.

## Otras páginas oficiales revisadas

- La página de [Bandos municipales](https://gibraleon.sedelectronica.es/citizen-service/f507acc1-2454-467b-99e2-3d8352a79f84) muestra temas informativos (limpieza de solares, abandono animal, fiebre del Nilo, colonias felinas y campaña de aceitunas), sin una lista de anuncios con fechas/expedientes independiente del tablón. Los bandos publicados sí aparecen en la categoría original «Bandos» del tablón.
- La página de [Elecciones](https://gibraleon.sedelectronica.es/citizen-service/d4a617df-39a4-4afa-a06d-0dcd7c5b4748) contiene enlaces informativos de censo y voto por correo, no otra lista municipal de publicaciones.
- El [Portal de transparencia](https://gibraleon.sedelectronica.es/transparency) agrupa documentación por obligaciones legales (incluye urbanismo y empleo público) y no presenta una gaceta o archivo de anuncios municipales independiente. Se conserva como enlace útil, fuera del conjunto del tablón.
- La [página municipal de Urbanismo](https://www.gibraleon.com/urbanismo/) ofrece información urbanística general, licencias y referencias a adaptación/modificaciones del planeamiento, pero no un inventario actualizado de expedientes/proyectos. No hay un feed de planeamiento verificado; por eso `proyectos.enabled: false`. Las solicitudes de licencias se describen como trámites, no como un registro público de licencias concedidas; `licencias.enabled: false`.
- La sede enlaza al [Perfil de contratante](https://contrataciondelestado.es/) y a los boletines oficiales. Son servicios separados; no se añaden sus avisos generales al tablón municipal. El BOP de Huelva es una gaceta provincial, no un espejo municipal dedicado.

## Resultado y límites

Captura vigente completa del único tablón municipal estructurado verificado. El archivo histórico de avisos expirados no está expuesto en las páginas públicas revisadas. No se detectó una réplica municipal dedicada alojada por la Diputación. Las publicaciones del tablón contienen materias variadas; no se aplican exclusiones por tema. La identificación oficial territorial se fija en provincia Huelva, comunidad autónoma Andalucía e INE `21035`.
