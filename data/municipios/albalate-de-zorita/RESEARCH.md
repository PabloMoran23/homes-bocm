# Albalate de Zorita (19006): fuentes oficiales

## Cobertura de anuncios

- Fuente capturada: [tablón oficial de la sede electrónica](https://albalatedezorita.sedelectronica.es/board/), plataforma Gestiona (`albalatedezorita.sedelectronica.es`). La portada oficial enlaza y muestra este tablón: [sede electrónica](https://albalatedezorita.sedelectronica.es/info.0).
- La lectura usa `municipio.gestiona_board.read_board`, que conserva categoría, procedimiento, expediente, descripción, fecha de publicación/fin cuando la sede las da y el enlace oficial al documento. No filtra por tema.
- Páginas inspeccionadas: la portada oficial `https://albalatedezorita.sedelectronica.es/info.0` (muestra los avisos recientes) y una página de listado `https://albalatedezorita.sedelectronica.es/board/` (HTTP 200); no hubo llamadas de paginación AJAX porque la lista no ofrecía «Mostrar más». No apareció una sección de archivo en esa página.
- Captura en vivo solicitada mediante `municipio.anuncios_runner.update`: 3 avisos, 0 clics de paginación, `truncated=false` / `complete=true`. Es una instantánea completa del listado vigente que ofrece el tablón, no un archivo histórico. No se hallaron fallos ni límites durante la lectura; la limitación es que el portal solo expone esos tres elementos vigentes en la lista pública revisada.
- Metadatos de la captura: aviso electoral «SE INFORMA SOBRE EL NUMERO DE ELECTORES NACIONALES RESIDENTES EN EL MUNICIPIO OCTUBRE 2026» (2026-11-23; expediente 675/2024; Procedimiento Genérico; categoría Anuncios); información pública de cánones (2026-08-28; expediente 691/2026; Procedimiento Genérico; categoría Anuncios); lista definitiva de candidatos a jurado (2025-02-14; expediente 94/2025; Procedimiento Genérico; categoría Anuncios). La sede no expuso fecha de fin ni adjuntos en las filas consultadas.
- La sede no ofrece una lista histórica adicional accesible desde la página del tablón inspeccionada. No se halló un archivo dedicado municipal aparte.

## Otras páginas y límites de alcance

- El [portal municipal](https://www.albalatedezorita.es/) y el servicio [Albalate de Zorita Informa](https://www.bandomovil.com/web.php?municipio=albalatedezorita) son enlaces útiles de noticias/comunicaciones municipales; no se identificaron como espejo oficial dedicado del tablón jurídico de la sede, por lo que no se mezclan noticias generales con anuncios oficiales.
- El [Boletín Oficial de la Provincia de Guadalajara](https://boletin.dguadalajara.es/boletin/) publica anuncios municipales, pero es el boletín provincial general, no un tablón municipal dedicado. Se deja fuera según el alcance de captura. El [perfil de contratante](https://albalatedezorita.sedelectronica.es/) es un servicio separado; no se incorpora como tablón.
- No se identificó un feed municipal fiable de planeamiento/inventario de proyectos. `proyectos.enabled=false`; la sede contiene trámites y documentos de transparencia, pero no se verificó que proporcionen un registro de actuaciones urbanísticas. Licencias y calendario quedan desactivados.

## Verificación

- Los tests locales comprueban un aviso no urbanístico con metadatos de origen y una lectura paginada de dos páginas mediante el lector compartido.
- Los archivos de captura de la ejecución local se guardan en el directorio `evidence/` de este lote.
