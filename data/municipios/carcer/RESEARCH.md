# Càrcer: fuentes municipales

Verificación realizada el 2026-12-06 mediante acceso público de solo lectura.

## Anuncios oficiales

- La página municipal [Seu Electrònica](https://carcer.es/index.php/seu-electronica/) enlaza «Accedix al tauler» a [https://carcer.sedelectronica.es/board/](https://carcer.sedelectronica.es/board/), el tablón oficial Gestiona del Ayuntamiento de Càrcer.
- También se revisó [Inicio de la sede](https://carcer.sedelectronica.es/info.0), que identifica «Tablón de anuncios» como servicio de la sede.
- Lector: `municipio.gestiona_board.read_board` compartido. La lectura en vivo visitó la portada `/board/`, encontró 2 anuncios, 0 páginas AJAX adicionales y `truncated=false` (lectura completa según la señal de fin del tablón). No se halló botón «Mostrar más» ni enlace a archivo histórico en la portada o en la página municipal.
- Campos disponibles en las dos filas: ID de documento, URL de previsualización, título, expediente, procedimiento, categoría («Anuncios»), descripción y fecha de publicación. Fechas visibles capturadas: `2026-10-14` y `2026-08-11`. No se obtuvieron fechas de fin ni enlaces adjuntos separados. La categoría de los avisos no se filtra; el ejemplo con procedimiento de selección de personal queda incluido.
- El tablón activo no acredita un archivo histórico público. El [BOP de València](https://bop.dival.es/bop/) publica avisos y documentos de Càrcer, pero es el boletín provincial general; queda fuera del alcance de captura municipal. El [perfil de contratante](https://carcer.sedelectronica.es/contractor-profile-list) es un servicio de contratación separado y también queda fuera.

## Planeamiento y proyectos

- La web municipal enlaza [Planejament urbanístic i normativa urbanística](https://carcer.es/index.php/planejament-urbanistic-i-normativa-urbanistica/), que a su vez enlaza el apartado oficial de sede [6.1 Planeamiento Urbanístico](https://carcer.sedelectronica.es/transparency/26df679f-147a-44d4-8d8a-93534bc0e9ae/).
- La página de Transparencia mostró carpetas `PLA GENERAL (7)`, `MODIFICACIÓ PUNTUAL Nº 1 (9)`, `MODIFICACIÓ PUNTUAL Nº 2 (1)` y `ESTUDI DE DETALL (1)`, además de enlaces al visor cartográfico valenciano y al Institut Cartogràfic Valencià. Las carpetas dependen de llamadas AJAX Wicket. En verificación pública directa, una expansión no entregó documentos y no fue posible confirmar títulos, URL de expedientes ni metadatos de publicación de los elementos internos.
- Por ello, aunque se confirma que el Ayuntamiento mantiene esta sección, no se puede formar un inventario verificable de proyectos con los registros accesibles; `proyectos.enabled=false`. La evidencia de cobertura queda documentada para investigación posterior. No se asignaron fechas ni coordenadas.
- La página [Plans, programes i estudis d’urbanisme i ambientals](https://carcer.es/index.php/plans-programes-i-estudis-durbanisme-i-ambientals/) es una descripción y enlace al apartado de Transparencia, no un listado público estático.

## Cobertura y estado

La captura de anuncios es del tablón vigente, no de un archivo histórico que no se ofrece de forma observable. No se agregan el BOP provincial general ni el servicio de contratación independiente. Las páginas oficiales visitadas fueron la web municipal de Seu Electrònica, el tablón y página inicial Gestiona, las dos páginas municipales de urbanismo y la carpeta de Transparencia de planeamiento. No hubo bloqueos de acceso en el tablón; la expansión de carpetas del archivo de planeamiento no expuso registros en la petición pública verificada.
