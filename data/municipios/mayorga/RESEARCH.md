# Mayorga: fuentes municipales

## Anuncios

- Fuente oficial: [Tablón de anuncios de la sede electrónica](https://mayorga.sedelectronica.es/board/), plataforma Gestiona. La página examinada muestra las columnas Documento, Expediente, Procedimiento, Categoría, Descripción y Fecha de Publicación, además del control «Mostrar más».
- Fuente adicional oficial: el portal municipal en la Diputación enlaza una página [Mi municipio en el BOP](https://mayorga.ayuntamientosdevalladolid.es/al-dia/mi-municipio-en-el-bop). Su RSS público está filtrado por el organismo Ayuntamiento de Mayorga y enlaza PDFs oficiales del [archivo del BOPVA](https://bop.sede.diputaciondevalladolid.es/boletines/). Esta es una gaceta dedicada a publicaciones municipales y se incluye. El adaptador llama al lector compartido Gestiona y une ese resultado con el RSS, deduplicando por identificador BOP cuando coincide.
- Configuración: `anuncios.enabled: true`, URL Gestiona oficial fijada en el manifest. La lectura no filtra por tema, categoría ni fecha. Los nuevos registros quedan pendientes de clasificación por el pipeline.
- El RSS devolvió 500 elementos, con **416 identificadores únicos** (84 elementos repetidos), y no expone un desplazamiento que permita continuar. Por alcanzar el tope de 500 se marca la captura completa como **truncada**; no se puede certificar cobertura anterior al elemento más antiguo observado. La [página general del BOPVA](https://bop.sede.diputaciondevalladolid.es/) es una gaceta provincial general y no se captura sin el filtro dedicado municipal. La sede de la Diputación mantiene su propio tablón, separado del Mayorga, y el perfil del contratante es también un servicio separado.

## Planeamiento, licencias y calendario

- No se verificó un inventario oficial municipal de instrumentos, expedientes o avisos urbanísticos con cobertura suficiente para usar como feed de proyectos. Por ello `proyectos.enabled: false`; los avisos urbanísticos que aparezcan en el tablón general sí entran en la captura de anuncios.
- No se verificó un registro público integral de licencias concedidas: `licencias.enabled: false`.
- `schedule.enabled: false`; no se configuró un calendario público municipal verificable. `geocode.jitter_missing: false`.

## Captura de revisión

Lectura realizada el 2026-12-06 con `municipio.anuncios_runner.update`, escribiendo en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Capturó **427 avisos únicos**: 14 del tablón Gestiona en **2 páginas** (página inicial más una petición «Mostrar más») y 416 registros BOP únicos; tres publicaciones coinciden entre los dos canales y se guardan una vez con el enlace BOP adicional. El RSS contenía 500 elementos con 84 duplicados y alcanzó el tope; el estado es `complete: false`, `truncated: true`.

El tablón proporcionó las categorías Anuncios (9), Presupuesto (2), Empleo Público (2) y Órganos de gobierno (1), además de título, expediente, procedimiento, descripción cuando estaba publicada, fecha de publicación y enlace de vista previa. El RSS BOP proporcionó títulos, categoría oficial `III.-ADMINISTRACIÓN LOCAL` (416), fecha de edición acreditada por la ruta del PDF y enlace directo al PDF; no proporciona expediente ni procedimiento para estos resultados. Las 427 entradas tienen una fecha ISO disponible, en el intervalo **2010-06-14 a 2026-12-04** (338 fechas distintas). Los registros BOP conservan el código del documento BOPVA y, en coincidencias, también el enlace y categoría del boletín.

La captura cubre todas las páginas accesibles del tablón vigente y todos los registros únicos visibles en el RSS municipal. La posible existencia de entradas BOP anteriores a las 500 posiciones del feed queda como brecha verificable por el tope del RSS; no se añaden avisos de la gaceta general sin el filtro municipal.
