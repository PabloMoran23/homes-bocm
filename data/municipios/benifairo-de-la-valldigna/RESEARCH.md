# Benifairó de la Valldigna (46059)

## Fuentes oficiales consultadas

- Tablón municipal Gestiona: <https://benifairodelavalldigna.sedelectronica.es/board/>. El sitio ofrece un tablón único con el selector en «Todos» y listado público. La página cargada en la captura mostró tres filas y no ofreció control «Mostrar más» ni archivos separados. Se guardó la salida de la captura local en `evidence/`.
- Sede electrónica municipal: <https://benifairodelavalldigna.sedelectronica.es/>. Enlaza a «Tauler d'anuncis»; no se identificó un espejo municipal adicional.
- Inventario de planificación de la Generalitat Valenciana (VAERSA), ficha específica del municipio: <https://desarrollo.vaersa.org/Planificacion/DetallePlanesMunicipio/335>. Incluye los documentos LOTUP, PLPIF y PLQ con enlaces públicos.
- Aviso oficial de aprobación del PLPIF en DOGV: <https://dogv.gva.es/datos/2020/10/30/pdf/2020_8941.pdf>.
- Sede de la Mancomunitat de la Valldigna: <https://lavalldigna.sede.dival.es/tablondeanuncios/>. Se revisó como alternativa potencial; es el tablón propio de la Mancomunitat, no una réplica dedicada a Benifairó, por lo que queda fuera de esta captura municipal.
- Referencia útil, fuera del alcance de la captura: BOP de València, <https://bop.dival.es/>. Es un boletín provincial general y no un tablero municipal dedicado.

## Captura del tablón

La lectura en vivo del 2026-12-06 visitó `https://benifairodelavalldigna.sedelectronica.es/board/` y completó la primera página pública; no había paginador ni archivo visible en el HTML obtenido. Capturó 3 avisos, con `fecha_publicacion` 2026-12-04, 2026-11-23 y 2026-11-19, y 0 clics de paginación. Los campos disponibles incluyen título del documento, expediente, procedimiento, categoría («Anuncis»), descripción, fecha de publicación y enlace de vista previa del documento. No se hallaron fechas de fin.

Los tres registros abarcan una convocatoria de sesión plenaria, una publicación sobre modificación presupuestaria y una comunicación de elecciones sindicales; no se filtró por materia. Se conservaron en estado de clasificación pendiente.

La sede es Gestiona, pero el HTML observado presenta las filas como `<tr>` sin la clase que requiere el selector histórico del lector compartido. El adaptador solo añade esa clase durante la lectura y delega en `municipio.gestiona_board.read_board` la sesión, la captura y la paginación AJAX. La normalización conserva las celdas y enlaces originales.

No se detectó una lista pública adicional de archivos del tablón municipal. El tablón se considera completo en la captura actual porque la respuesta pública no ofrecía «Mostrar más» y mostró «Todos»; si la sede publica paginación posteriormente, el lector compartido la recorrerá y reflejará cortes como captura truncada.

## Planificación y cobertura

Se mantiene `proyectos.enabled: true` porque la ficha oficial de VAERSA expone inventario específico de Benifairó de la Valldigna. El adaptador entrega los tres documentos enlazados en esa ficha (LOTUP, PLPIF y PLQ), como inventario documental sin coordenadas ni geometría inferida. La petición HTTP directa de la ficha agotó el tiempo de espera en esta ejecución; por eso el adaptador usa los tres enlaces directos comprobados en la ficha oficial como catálogo de respaldo cuando VAERSA no responde. Esta alternativa conserva el inventario verificado, pero no descubre futuras incorporaciones hasta que vuelva a responder la ficha. El DOGV confirma que el PLPIF municipal fue aprobado el 2020-10-21 y publicado el 2020-10-30. La ficha de VAERSA indica aprobación del documento LOTUP el 2024-03-05 y año de aprobación del PLQ 2015; solo se expresan fechas ISO cuando la fuente proporciona día, mes y año.

`licencias.enabled` y `schedule.enabled` están desactivados: no se verificó un registro público fiable de licencias ni una fuente oficial de ejecución programada. `geocode.jitter_missing` permanece desactivado; no se generan coordenadas.
