# Montbrió del Camp: fuentes y captura

## Tablón municipal

- Fuente activa oficial: [Tauler d'anuncis de la Seu Electrònica](https://montbriodelcamp.eadministracio.cat/board/), plataforma ePublico Gestiona. Se usa el lector compartido `municipio.gestiona_board.read_board` para conservar todas las categorías y seguir la paginación Gestiona.
- Enlace oficial de descubrimiento: [Tauler d'edictes i anuncis de la transparencia municipal](https://seu-e.cat/ca/web/montbriodelcamp/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics/tauler-d-edictes-i-anuncis). Esta página indica que los anuncios publicados hasta el 31-12-2017 están en e-TAULER y los posteriores en la sede electrónica.
- Captura en `evidence/`: `anuncios.jsonl` y `anuncios_state.json`, más `montbrio_board_page_1.html` y `legacy_etabler_response.html` como evidencia de las respuestas públicas consultadas.

## Resultado de la captura en vivo

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/` el 2026-12-06 (UTC: 2026-12-05): 7 anuncios, 0 clics «Mostrar más», 1 página del tablón actual, 7 IDs únicos y 7 registros con `clase: pendiente`. El estado queda `complete: false` porque el archivo histórico municipal enlazado no es accesible como listado.

La respuesta del tablón actual fue HTTP 200 y contiene siete filas. El lector no encontró botón de página siguiente; no se limitó por fecha, tema ni categoría. Metadatos de fecha de publicación documentados por la sede:

| Fecha | Categoría publicada | Procedimiento | Expediente | Título |
|---|---|---|---|---|
| 2026-12-03 | Ocupació pública | Seleccions de Personal i Provisions de Llocs de treball | 1188/2026 | Acta de constitució i realització prova llengües |
| 2026-11-27 | Anuncis | Planificació i Ordenació de Personal | 1430/2026 | Anunci |
| 2026-11-17 | Ocupació pública | Planificació i Ordenació de Personal | 1192/2026 | Anunci |
| 2026-10-13 | Urbanisme | Certificats o Informes | 682/2026 | Anunci d'aprovació definitiva |
| 2026-01-29 | Anuncis | Calendari Fiscal | 46/2026 | Anunci del Calendari Fiscal |
| 2025-10-06 | Pressupost | Planificació Pressupostària | 1239/2025 | Anunci PEF Signat |
| 2025-06-02 | Anuncis | Eleccions | 1051/2024 | Exp 25-24 LLISTAT Aj. Montbrió del Camp |

Las descripciones y enlaces de vista previa se guardan por fila en `anuncios.jsonl`. No se extrajo una fecha final de exposición ni adjuntos aparte de los enlaces oficiales de vista previa.

## Cobertura histórica parcial

Se consultó el enlace histórico oficial `https://tauler.seu.cat/inici.do?idens=4308840003`. Respondió HTTP 200, pero redirigió a `https://tauler.seu-e.cat/inici?idEns=4308840003` y devolvió una aplicación SPA genérica (1.727 bytes) sin identificador del ayuntamiento ni registros del archivo. No se encontró una API/listado público en esa respuesta. El adaptador conserva los siete registros actuales y establece `truncated: true` para indicar esta brecha verificable. No se afirma que el archivo histórico esté vacío.

## Planeamiento y fuentes separadas

- La web municipal publica la documentación del POUM y su [página de urbanismo](https://www.montbriodelcamp.cat/ajuntament/urbanisme/index.html), con enlaces al RPUC y al Mapa Urbanístic de Catalunya. Es documentación del plan vigente, no un inventario actualizado y completo de expedientes municipales de planeamiento; por eso `proyectos.enabled: false`. La sede Gestiona sí incorpora cualquier anuncio urbanístico en el mismo tablón general.
- La [página municipal de documentación urbanística](https://www.montbriodelcamp.cat/ajuntament/urbanisme/documentacio/index.html) ofrece documentos del POUM, y las [modificaciones puntuales](https://www.montbriodelcamp.cat/ajuntament/urbanisme/modificacions-puntuals/index.html) describen actuaciones concretas, pero no se verificó un feed fiable de nuevas actuaciones para alimentar el flujo normal de proyectos.
- El BOPT general de Tarragona y el perfil independiente de contratación no se incluyen como tablones municipales. El enlace al perfil de contratante aparece en transparencia, pero es un servicio de contratación separado; se deja fuera según el alcance de captura.
- Licencias y calendario de ejecución quedan desactivados (`licencias.enabled: false`, `schedule.enabled: false`); no se verificó un registro público fiable de licencias concedidas ni un calendario municipal de proyectos.
