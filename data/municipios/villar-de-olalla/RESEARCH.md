# Investigación: Villar de Olalla

## Fuentes oficiales comprobadas

- Tablón completo de la sede electrónica (Gestiona): https://villardeolalla.sedelectronica.es/board/ . Es la fuente primaria elegida; lectura completa mediante el lector compartido.
- Inicio de la sede: https://villardeolalla.sedelectronica.es/ y portada/página informativa: https://villardeolalla.sedelectronica.es/info.0 . Muestran un bloque de novedades y un botón «Más publicaciones» en la interfaz, además de enlaces a los trámites temáticos. El tablón Gestiona expone el listado vigente completo; estas páginas son presentación/enlaces, no un archivo municipal separado verificado.
- Web municipal alojada por Diputación: https://villardeolalla.dipucuenca.es/ . Su sección «Tablón de Anuncios» (https://villardeolalla.dipucuenca.es/index.php/joomla/2014-01-17-01-10-07) solo enlaza a la sede electrónica y no contiene publicaciones propias. El perfil del contratante enlaza a la Plataforma de Contratación del Sector Público, fuente independiente excluida del alcance.
- Web oficial del Ayuntamiento: https://villardeolalla.com/ordenanzas/ y https://villardeolalla.com/empleo/ . Se consultaron como posibles inventarios adicionales. Ordenanzas es un índice de normativa municipal sin anuncios; Empleo es una página temática y no sustituye al tablón universal. Documentos alojados en la web municipal que reproducen anuncios del BOP no constituyen un tablón municipal separado.
- Se buscó un inventario municipal oficial de planeamiento/proyectos. No se verificó un feed público fiable de proyectos o planeamiento con inventario consultable; la ordenanza y los avisos urbanísticos del tablón no acreditan un registro de proyectos. Por ello `proyectos.enabled: false`. Las publicaciones urbanísticas del tablón siguen incluidas en la captura universal.

## Captura de anuncios

- Lector: Gestiona compartido (`anuncios.enabled: true`, sin lector personalizado).
- URL: https://villardeolalla.sedelectronica.es/board/
- Captura local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, guardados por `municipio.anuncios_runner.update` el 2026-12-06. Estado `complete: true`, 5 avisos, 0 clics «Mostrar más», sin errores ni truncamiento. No se aplicaron filtros; los cinco mantienen `clase: pendiente`.
- Fechas de publicación expresas recibidas: 2026-12-03 (2), 2026-12-01 (2), 2025-01-24 (1). Categorías originales: «Anuncios» (4) y «Presupuesto» (1). Procedimientos: «Declaraciones Responsables o Comunicaciones» (2), «Modificaciones Presupuestarias» (1), «Cierre y Liquidación del Presupuesto» (1) y «Participación Ciudadana y Consultas Populares» (1). Expedientes y descripciones se conservan en JSONL; el tablón entrega URLs públicas `preview-document` UUID para cada documento.
- El resultado es una lectura completa del listado que la sede expone como vigente en esta ejecución; no se atribuye al tablón histórico completo ni a publicaciones de fuentes provinciales generales.

## Cobertura y límites

La captura incluye todas las filas del tablón municipal vigente a la fecha de ejecución, independientemente de materia, categoría o antigüedad visible. El sitio no ofreció dentro del listado del tablón una paginación activa ni un archivo histórico independiente durante la captura. El espejo de Diputación no añade registros. No se captura el BOP provincial general, ni la contratación independiente. No se verificaron geometrías ni coordenadas; no se inventan.
