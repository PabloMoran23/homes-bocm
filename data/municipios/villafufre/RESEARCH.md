# Villafufre: fuentes oficiales municipales

## Tablón y avisos públicos

- Fuente principal: [Tablón de anuncios de la sede electrónica](https://villafufre.sedelectronica.es/board/), plataforma Gestiona. Se configura el lector compartido `municipio.gestiona_board.read_board` en el manifest.
- Página institucional revisada: [Inicio de la sede](https://villafufre.sedelectronica.es/info.0). Muestra una selección de avisos recientes y enlaza el tablón completo. El tablón dedicado es la fuente de captura, no la selección de portada.
- Captura pública en vivo realizada mediante `municipio.anuncios_runner.update` el 2026-12-06 UTC, con salida local en `evidence/`: 4 anuncios, 0 clics de paginación, `truncated=false` y `complete=true`.
- En la respuesta actual se visitó una página del tablón. No se encontró un archivo histórico ni un enlace de archivo en la sede; el tablón consultado expone los anuncios vigentes. La portada es un resumen, no una réplica exhaustiva.
- Los cuatro registros capturados incluyen título, enlace oficial de vista previa del documento, expediente, procedimiento, categoría, descripción y fecha de publicación. Las fechas publicadas fueron 2026-12-01 (2), 2026-11-20 (1) y 2026-02-12 (1). No se expuso fecha de fin en las filas del tablón. Cada URL `preview-document` abre una página oficial de documento que muestra su vista PDF.
- La captura incluye contenido de distintas materias: becas/ayudas, empleo público y urbanismo. Se conserva la categoría/procedimiento tal como los publica Gestiona; no se filtra por tema.
- No se ha añadido el BOC general de Cantabria ni el perfil de contratación como feeds municipales: son servicios separados y no se verificó que constituyan un archivo dedicado del tablón.

## Planeamiento y proyectos

- Se identificó una fuente municipal verificable de documentación urbanística: la [Memoria de la Delimitación de Suelo Urbano](https://www.villafufre.es/wp-content/uploads/2024/05/Memoria.pdf) explica que Villafufre carece de plan urbanístico municipal general; y la [Normativa de la Delimitación de Suelo Urbano](https://www.villafufre.es/wp-content/uploads/2024/05/NORMATIVA.pdf) recoge la normativa aplicable.
- Se mantiene `proyectos.enabled: true` como inventario documental municipal, separado de los anuncios. Los registros no aportan fecha de aprobación verificada, geometría ni feed público de expedientes de planeamiento en tramitación; por ello `publication_ready` es falso y no se inventan fechas.
- El registro de planeamiento autonómico AUCAN es el lugar oficial para ampliar la investigación del instrumento vigente, pero no se incorporó un scraper independiente en este lote.

## Configuración y límites

- Código INE: `39100`; provincia: Cantabria; comunidad autónoma: Cantabria.
- `licencias.enabled=false`: no se verificó un registro público fiable de licencias concedidas.
- `schedule.enabled=false`; `geocode.jitter_missing=false`.
- La lectura del tablón fue completa para lo que la sede expone en la página pública observada. No se halló un archivo histórico público, así que no se afirma cobertura histórica.
