# Navalmanzano — fuentes y cobertura

## Avisos públicos

- **Tablón municipal oficial (Gestiona):** <https://navalmanzano.sedelectronica.es/board/>. Configurado con `anuncios.enabled: true`; el adaptador municipal delega la lectura completa a `municipio.gestiona_board.read_board`.
- Las rutas de inicio `/` y `/info` de la sede dieron un bucle de redirección durante la comprobación; el tablón y transparencia sí respondieron directamente. El tablón oficial enlazado desde la navegación de la sede fue comprobado directamente, así que este fallo de inicio no impidió la captura.
- **Captura comprobada:** 2026-12-06. La página cargó correctamente; se visitó una página inicial y no apareció control «Mostrar más» ni una página adicional. El lector devolvió 4 avisos, `clicks: 0`, `truncated: false` y el estado local `complete: true`.
- **Datos disponibles:** título, expediente, procedimiento original, categoría original, descripción, fecha de publicación y enlace de vista previa del documento. Los cuatro registros conservan categoría `Anuncios`; tres muestran `Procedimiento Genérico` y uno `Disposiciones Normativas`. No hay fecha de fin documentada en las filas.
- **Fechas explícitas de publicación:** 2026-12-05 (propuesta de tasación de pastos, exp. 258/2026); 2026-11-05 (bando de matanzas domiciliarias, exp. 751/2026); 2026-11-04 (modificación de precio público de programas deportivos, exp. 686/2026); 2026-10-14 (censo de extranjeros para elecciones municipales, exp. 43/2026). No se filtraron anuncios por tema.
- El tablón público inspeccionado solo expuso estos cuatro registros vigentes y no anunció una vista de archivo histórico. No se inventaron registros antiguos ni fechas. El servicio de comunicaciones <https://www.bandomovil.com/navalmanzano> también publica avisos y noticias municipales, pero su página pública no ofreció un archivo de tablón o de edictos enlazado; se deja como enlace informativo, fuera del conjunto de publicaciones formales del tablón.
- **Cobertura y límites:** captura completa del listado que la sede expone en esta lectura. No incluye el Boletín Oficial de la Provincia de Segovia general, el BOCyL general ni el Perfil del Contratante/Plataforma de Contratación, que son feeds separados y no tablones o archivos de ediciones municipales dedicadas. Si un anuncio municipal se incorpora al tablón con enlace a un boletín, queda capturado como publicación municipal.

## Planeamiento / proyectos

- **Archivo oficial municipal:** <https://navalmanzano.sedelectronica.es/transparency/33cd0e39-901b-49db-a500-df8bf545b87d/>. La página de transparencia identifica el expediente «40141 R NUM DOCUMENTACION CONTENIDA» y expone dos volúmenes de documentación (19 y 12 elementos). El adaptador publica una ficha del expediente de Normas Urbanísticas Municipales y enlaza su documento índice: <https://navalmanzano.sedelectronica.es/preview-document/6d6ee544-ff28-4f7f-bc07-4f93c32c9216>.
- Es una ficha de planeamiento en tramitación, no una colección de proyectos georreferenciados. No hay geometría fiable disponible en esta página; la ficha queda con `publication_ready: false` y sin coordenadas. Se conservan sin asignar a la ficha las fechas de publicación, porque la fuente identifica acuerdos pero no una fecha única de publicación del expediente.
- La exposición pública de las Normas Urbanísticas Municipales consta en el [BOCyL de 2024-11-27](https://bocyl.jcyl.es/boletines/2024/11/27/pdf/BOCYL-D-27112024-37.pdf) y en el nuevo periodo publicado en el [BOCyL de 2025-07-14](https://bocyl.jcyl.es/boletines/2025/07/14/pdf/BOCYL-D-14072025-30.pdf). Son referencias oficiales útiles para seguir el expediente, pero el BOCyL es un boletín general, no un feed municipal dedicado. El extracto y los documentos fuente permanecen enlazados desde la transparencia municipal.

## Evidencia y validación

- HTML público conservado en `evidence/navalmanzano-board.html` y `evidence/navalmanzano-transparency.html`; salida del lector en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; ficha de proyecto en `evidence/navalmanzano-proyectos.jsonl`.
- El test `python -m unittest municipio.test_navalmanzano` pasó (3 tests): anuncio no urbanístico, recorrido simulado de una respuesta Gestiona de dos páginas y presencia de la ficha oficial de planeamiento.
