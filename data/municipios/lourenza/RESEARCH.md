# Lourenzá — investigación de fuentes

## Tablón municipal

Fuente oficial principal: [Tablón de anuncios de la sede electrónica](https://concellodelourenza.sedelectronica.gal/board/). La sede identifica al Concello de Lourenzá y su proveedor es esPublico Gestiona. Se configura el lector compartido `municipio.gestiona_board`; el tablón entrega las filas con expediente, procedimiento, categoría, descripción y fecha explícita de publicación. La lista cargada no presentó botón «Mostrar más» ni control de página en la captura revisada.

También se revisó la portada [Sede electrónica de Lourenzá](https://concellodelourenza.sedelectronica.gal/info.0), que enlaza al mismo tablón. Su módulo de portada muestra una selección reciente, no es una lista independiente. La web municipal publica una categoría de noticias llamada [Anuncios del Ayuntamiento (español)](https://www.concellodelourenza.gal/es/taxonomy/term/5/0), pero su feed RSS contiene cuatro entradas editoriales antiguas (2013, 2009 y 2008) y la página no presenta un archivo paginado de edictos; no se trata como boletín oficial ni se mezcla con los edictos de sede. Es útil para noticias municipales, pero no aporta avisos oficiales adicionales verificados.

El [BOP de Lugo](https://deputacionlugo.gal/boletin-oficial-da-provincia) publica edictos municipales y ofrece su propio archivo, pero es el boletín provincial general, no un espejo dedicado exclusivamente al Concello de Lourenzá. Se deja como enlace de consulta y se excluye de esta captura por el alcance indicado. También se excluye el perfil de contratante separado, al no ser un tablón municipal ni un archivo oficial de edictos.

## Captura en vivo

Captura realizada con `municipio.anuncios_runner.update` y `manifest._output_dir` dirigido a `evidence/`.

- Feed leído: tablón Gestiona oficial, `https://concellodelourenza.sedelectronica.gal/board/`.
- Páginas visitadas: página inicial del tablón; no ofreció paginador ni control «Mostrar más».
- Registros: 5; IDs de documento UUID estables del tablón.
- Fechas de publicación explícitas: 2026-12-03, 2026-12-02, 2026-11-20, 2026-11-17 y 2026-11-05.
- Metadatos de cada fila: título publicado, expediente, procedimiento, categoría, descripción y URL de vista del documento. No se mostró fecha de fin.
- Categorías originales: cuatro `Anuncios`, uno `Bandos`. Procedimientos originales: padrón de habitantes (dos variantes), padrón fiscal y bandos de servicios sociales.
- Resultado: cinco avisos, lectura completa según la página pública observada (`truncated: false`). No se aplicaron filtros por tema, categoría ni fecha.

La sede lista solo los avisos expuestos actualmente; no muestra archivo público en la interfaz inspeccionada. Por tanto, la captura cubre la lista pública expuesta, no avisos retirados anteriormente. La página anunció cinco filas; se verificaron todas. La portada mostró solo tres recientes, y el lector usó la lista completa, no la selección de portada.

## Planeamiento y proyectos

Las actas municipales mencionan la «Revisión e adaptación ás LASGA das Normas Subsidiarias de Planeamento», aprobadas definitivamente en 1995. El [EidoLocal de la Xunta, ficha de Lourenzá](https://www.eidolocal.gal/es/guialocal/fichaguia?codigoEELL=27027&tab=8) identifica el instrumento «Normas Subsidiarias de Planeamento». Estas referencias acreditan planeamiento vigente, pero no forman un feed municipal actualizado de expedientes o modificaciones para la salida ordinaria de proyectos. No se inventan registros a partir de actas sueltas: `proyectos.enabled` queda en `false` hasta que exista una fuente fiable e inventariable. La [normativa municipal](https://www.concellodelourenza.gal/pagina/normativa-municipal) y el [Perfil del contratante municipal](https://www.concellodelourenza.gal/node/57) son enlaces oficiales útiles, pero no constituyen feeds de planeamiento.

No se encontró una fuente pública que exponga un registro completo de licencias concedidas; `licencias.enabled` queda en `false`. `schedule.enabled` y geocodificación de ubicaciones ausentes también quedan desactivados.
