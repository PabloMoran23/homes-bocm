# Riosa — INE 33058

Verificación en vivo: 2026-12-06.

## Tablón municipal

Fuente principal: [Tablón de anuncios de la sede electrónica de Riosa](https://riosa.sedelectronica.es/board/), una sede Gestiona oficial. La portada de la sede enlaza al tablón: [inicio](https://riosa.sedelectronica.es/info.0). La lectura HTTP del tablón respondió correctamente y el lector compartido `municipio.gestiona_board.read_board` recorrió la lista completa con una página inicial y una petición «Mostrar más» (`clicks: 1`). Resultado: **26 avisos**, `truncated: false`, `complete: true`.

La captura incluyó anuncios de empleo, bandos, gestión presupuestaria, fiscalidad y órganos de gobierno, entre otros. Se preservaron las 26 filas sin filtros: las 26 tienen título, descripción y enlace de documento; el tablón acredita categoría y procedimiento en las filas en que los muestra. Las fechas explícitas abarcan desde 2023-06-26 hasta 2026-12-03. Las categorías de origen capturadas fueron: Anuncios (16), Bandos (6), Empleo Público (3) y Órganos de gobierno (1). Un ejemplo no urbanístico incluido es «BANDO venta ambulante 2026», categoría «Bandos», expediente 1172/2026, publicado 2026-12-01.

El detalle documental queda enlazado desde cada fila como `preview-document` en `riosa.sedelectronica.es`; se conservan también expediente, procedimiento, categoría, descripción y fecha cuando la fuente los facilita. Los nuevos registros quedan con `clase: pendiente` para clasificación posterior.

Se revisó la navegación de la sede. El enlace «Archivo» de la portada lleva al catálogo de trámites ([dossier.1](https://riosa.sedelectronica.es/dossier.1)), no a un archivo de publicaciones. El tablón no ofrece enlace a un histórico separado; muestra avisos desde 2023-06-26 en la instantánea consultada. No se encontró una segunda lista oficial municipal de avisos. La sede enlaza además al perfil del contratante, pero es un servicio de contratación separado y no forma parte del tablón municipal. Los anuncios con referencia a BOPA ya figuran como filas del tablón; no se añadió el BOPA general como fuente municipal.

## Planeamiento

La página municipal [Normativa urbanística](https://www.ayuntamientoriosa.com/normativa-urbanistica) identifica y enlaza el **Plan General de Ordenación y Catalogo urbanístico Ayuntamiento de Riosa**:
[documento PDF municipal](https://www.ayuntamientoriosa.com/documents/513878/2763972/plangralordenacion.pdf/e8dc80fc-00d3-4d29-9894-1177fa4df0b4). El adaptador publica ese instrumento como inventario urbanístico municipal (un registro). La página no documenta una fecha de publicación ni ofrece geometría asociada, por lo que ambos datos quedan vacíos y `publication_ready` es falso.

La página municipal enlaza también el [Registro de Planeamiento y Gestión Urbanística del Principado](https://www28.asturias.es/rpgur/action/publico/welcome) y el [Visor de Mapas Urbanísticos de Asturias](http://visorrpgur.asturias.es:8092/Visor_Urbanismo_RPGUR/Visor/VisorRPGUR.php). El host del registro (`www28.asturias.es`) no resolvió durante la comprobación directa, así que no se automatiza como feed. El visor es útil para consulta territorial; no se acreditó una capa descargable vinculada al documento municipal. Se conserva el inventario municipal verificable como salida normal de proyectos y se deja la publicación sin geometría.

## Ejecución y cobertura

Captura local a través de `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: 26 avisos, 1 clic, 0 errores y lectura completa. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. También se ejecutó el inventario de planeamiento: 1 registro en `evidence/proyectos.jsonl`.

La cobertura de avisos corresponde al tablón público actual completo, incluidas todas las páginas accesibles; no incluye avisos ya retirados que no aparezcan en un archivo público separado. No se omite ningún feed provincial general ni plataforma de contratación independiente porque no son tablones municipales dedicados. No se usa geocodificación sustitutiva: `geocode.jitter_missing: false`; licencias y calendario están desactivados.
