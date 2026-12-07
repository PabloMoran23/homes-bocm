# Amoeiro: fuentes y cobertura

## Anuncios oficiales

- Tablón principal: [Sede electrónica de Amoeiro, tablón](https://amoeiro.sedelectronica.es/board/). Es una sede Gestiona; el manifest activa el lector compartido (`anuncios.enabled: true`) con esa URL oficial.
- Página de inicio y vista previa del tablón: [Sede electrónica](https://amoeiro.sedelectronica.es/info.0). La portada muestra una selección reciente, no el listado completo. Se captura el listado `/board/`.
- Web municipal: [Servicios municipales](https://www.amoeiro.gal/servizos-municipais/), con enlace a la sede. No se encontró allí un segundo tablón o archivo de anuncios.
- No se identificó un espejo oficial del tablón alojado por la Deputación. El [Boletín Oficial da Provincia de Ourense](https://bop.depourense.es/portal/) es un boletín provincial general y el perfil en la Plataforma de Contratación del Sector Público es un servicio separado; ambos quedan fuera de esta captura municipal según el alcance definido.

La portada de la sede enlaza al tablón, y la página oficial del tablón devuelve directamente el listado vigente. No expone paginador «Mostrar más» en la lectura comprobada ni una ruta de archivo histórico. El tablón Gestiona indica publicaciones visibles/expuestas; por tanto, la captura acredita los registros actualmente mostrados, no un histórico de anuncios retirados.

## Planificación

- Archivo oficial de planeamiento: [SIOTUGA, documentos de Amoeiro](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/AMOEIRO/). Se verificaron los documentos [PXOM aprobado definitivamente](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/AMOEIRO/documents/26234ca116.pdf) y [normativa del PXOM](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/AMOEIRO/documents/26234no000.pdf), ambos con respuesta HTTP 200 y tipo PDF. La Xunta fecha la aprobación definitiva del plan el 2007-09-07.
- [Modificación puntual 1 (Vendanova), publicación municipal](https://www.amoeiro.gal/2014/07/29/aprobacion-definitiva-da-modificacion-puntual-no-1-do-pxom-vendanova/). La Xunta indica aprobación definitiva el 2014-07-21; la página municipal está publicada el 2014-07-29.
- [Informe ambiental estratégico de la modificación puntual 2, expediente 2024AAE2917](https://medioambiente.xunta.gal/busca-por-palabra-clave?_aaeKeyword_WAR_aae__spage=%2Fportlet_action%2Faae%2FdetalleProxecto%3Fid%3D2702&_aaeKeyword_WAR_aae_accion=descarga&_aaeKeyword_WAR_aae_id=2702&_aaeKeyword_WAR_aae_idCodigo=14363&p_p_cacheability=cacheLevelPage&p_p_col_count=1&p_p_col_id=column-2&p_p_id=aaeKeyword_WAR_aae&p_p_lifecycle=2&p_p_mode=view&p_p_state=normal). Este registro oficial acredita una fase de evaluación ambiental; no acredita aprobación definitiva. No se asigna fecha de publicación ni coordenadas.

El adaptador deja los documentos del PXOM y sus modificaciones en la salida de proyectos, sin geometría inferida. La salida representa los documentos oficiales localizados y verificados; el informe de la MP2 acredita la etapa ambiental, no el expediente municipal completo ni su aprobación final. La sede/tablón continúa siendo la fuente de anuncios para publicaciones de planeamiento y exposición pública.

## Captura en vivo y metadatos

Lectura realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir = evidence/`.

- Feed leído: `https://amoeiro.sedelectronica.es/board/` (Gestiona compartido).
- Páginas: 1 página inicial; 0 peticiones de «Mostrar máis»; 5 filas únicas; `truncated: false`, `complete: true`.
- Se conservan para cada aviso el identificador de documento y el enlace oficial `preview-document`, título, expediente, procedimiento, categoría y descripción tal como los expone el tablón. Las cinco filas documentan fecha de publicación ISO: 2026-12-02, 2026-10-05, 2026-02-11, 2025-11-07 y 2025-01-02. No se generan fechas de fin ni enlaces de adjuntos que no aparecen en la tabla capturada.
- El conjunto incluye materias distintas, entre ellas notificación, empleo, calendario fiscal, plan antifraude y jurado; no se aplican filtros de asunto, fecha o categoría. El registro no urbanístico «NOTIFICACIÓN CONCELLO DE AMOEIRO» se conserva.
- Evidencia conservada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

No se observaron fallos de página ni límites en la lectura en vivo. El límite de cobertura es temporal: el lector compartido devuelve los anuncios expuestos ahora en el tablón, y no existe archivo público descubierto para recuperar anuncios retirados.
