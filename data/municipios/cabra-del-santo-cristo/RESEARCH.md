# Cabra del Santo Cristo: fuentes y captura municipal

## Cobertura

La sede electrónica del Ayuntamiento identifica el tablón de anuncios en
`https://cabradelsantocristo.sedelectronica.es/board/`. El aviso legal municipal
identifica `https://cabradelsantocristo.sedelectronica.es/info.0` como la sede
electrónica oficial. La plataforma es Gestiona, por lo que el manifest activa
`anuncios.enabled: true` y configura la URL oficial para el lector compartido.
No se filtra por tema, categoría ni fecha. Las publicaciones nuevas quedan con
`clase: pendiente`.

El tablón devuelve el listado público vigente completo mediante su página
`/board/`; en la captura no apareció el control AJAX «Mostrar más» y no se
realizaron solicitudes de paginación. Tampoco ofrece enlace o control visible a
un archivo histórico. Por tanto, la cobertura comprobada comprende los avisos
que el Ayuntamiento mantiene expuestos en el tablón público; no permite afirmar
que se incluyan avisos ya retirados ni hay un archivo público adicional
identificado. No se marca truncamiento porque el lector alcanzó el final de la
lista expuesta. La prueba unitaria simula dos páginas para comprobar que la
paginación Wicket se recorre cuando la fuente la ofrece.

## Fuentes consultadas

- Tablón municipal oficial (capturado):
  https://cabradelsantocristo.sedelectronica.es/board/
- Sede electrónica, página de inicio enlazada por el aviso legal:
  https://cabradelsantocristo.sedelectronica.es/info.0
- Aviso legal municipal que confirma la titularidad de la sede:
  https://aytocabradelsantocristo.com/aviso-legal/
- Página municipal de ordenanzas (contenido normativo de referencia, no un
  listado alternativo del tablón):
  https://aytocabradelsantocristo.com/ordenanzas-municipales/
- Boletín Oficial de la Provincia de Jaén:
  https://bop.dipujaen.es/
  Es el boletín provincial general, no una réplica dedicada al tablón
  municipal; queda fuera de esta captura. Sus edictos municipales son una
  fuente útil para consultar publicaciones provinciales y no se contabilizan
  como publicaciones omitidas del tablón.

## Captura en vivo

Lectura realizada el 2026-12-06 con
`municipio.anuncios_runner.update` y `manifest._output_dir` establecido en
`evidence/`. Resultado: `status=ok`, 6 anuncios, 0 clics AJAX,
`truncated=false`, estado `complete=true`. Los seis registros se conservaron
con IDs Gestiona estables, expediente, título, descripción, procedimiento,
categoría, fecha de publicación documentada y URL pública del documento.
Ninguno de los registros expuso fecha de fin ni URL de adjunto separada en las
filas del tablón; las URL `preview-document` se conservaron como URL del
documento. Todas las capturas siguen pendientes de clasificación.

| Fecha publicada | Título | Expediente | Procedimiento | Categoría |
| --- | --- | --- | --- | --- |
| 2026-12-03 | APERTURA PLAZO SOLICITUD SERVICIO GUARDERIA TEMPORERA | 1300/2026 | Procedimiento Genérico | Anuncios |
| 2026-11-25 | TRASLADO ELECTORES | 1066/2026 | Elecciones | Bandos |
| 2026-11-09 | report_017-CABRA DEL SANTO CRISTO | 29/2026 | Procedimiento Genérico | Anuncios |
| 2026-11-09 | report_20261029_COMUNICACION_IP_AYTO_2025 03706_1 | 1213/2026 | Procedimiento Genérico | Anuncios |
| 2026-10-21 | BANDO AUTORIZACION CORTE CALLE | 11/2026 | Procedimiento Genérico | Bandos |
| 2025-01-10 | LISTADO | 1145/2024 | Procedimiento Genérico | Anuncios |

La salida local está preservada en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`.

## Planeamiento, licencias y programación

La Diputación de Jaén publica un inventario municipal de desarrollo
urbanístico que incluye Cabra del Santo Cristo:
https://www.dipujaen.es/export/sites/default/galerias/galeriaDescargas/diputacion/dipujaen/infraestructuras-municipales/Urbanismo/DESARROLLO-ACTUAL_noviembre20.pdf
El ejemplar localizado es de noviembre de 2020, por lo que no es un feed
vigente verificable para la captura normal de proyectos. Por ello
`proyectos.enabled: false`. El BOP Jaén publica edictos y aprobaciones, pero es
un boletín provincial general y no sustituye un feed municipal de proyectos.
La página de ordenanzas municipales tampoco documenta un registro vigente de
licencias o expedientes de planeamiento; quedan `licencias.enabled: false` y
`schedule.enabled: false`. No se asignan coordenadas. `geocode.jitter_missing`
permanece en `false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_cabra_del_santo_cristo`
ejecutó dos pruebas correctamente: parseo de un aviso no urbanístico con
metadatos de origen y paginación/deduplicación de una respuesta Wicket de dos
páginas.
