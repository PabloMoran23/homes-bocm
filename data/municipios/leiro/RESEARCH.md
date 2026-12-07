# Leiro: fuentes oficiales y cobertura

## Tablón municipal

- Fuente de captura: [Taboleiro de anuncios da sede electrónica](https://leiro.sedelectronica.es/board/), Gestiona oficial, consultado el 2026-12-06. La sede principal enlaza este tablón como «Taboleiro de anuncios».
- El lector compartido Gestiona leyó la lista completa en una página: 8 avisos, 0 clics de paginación, `truncated=false` y `complete=true`. La página no presentó control «Mostrar máis» ni enlaces de páginas adicionales. El enlace «Arquivo» de la sede lleva a `https://leiro.sedelectronica.es/dossier.1`, catálogo de trámites y consulta de fondos de archivo (no archivo histórico del tablón); no se encontró un listado histórico de avisos.
- Se conserva la respuesta HTML de la primera página en `evidence/board-page-1.html`, la página de archivo/trámites visitada en `evidence/archive-page.html`, y la salida reproducible de la captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Los 8 avisos son capturas pendientes de clasificación. La sede facilita UUID/documento, título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha de publicación. No mostró fecha de fin ni enlaces adjuntos separados en las filas. Metadatos de origen:

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría |
| --- | --- | --- | --- | --- |
| 2026-12-03 | Publicación BOP 3T 2026 | 570/2025 | Procedemento Xenérico | Anuncios |
| 2026-12-03 | Publicación BOP tarifas 2027 | 634/2026 | Procedemento Xenérico | Anuncios |
| 2026-11-27 | ACORDO_Convocatoria_actas_previas-Galego | 652/2026 | Axendas de Actividades | Anuncios |
| 2026-11-27 | Anexo | 652/2026 | Axendas de Actividades | Anuncios |
| 2026-10-16 | AUDITORÍA - ABASTECIMIENTO-LEIRO R02 | 341/2026 | Subvencións Solicitadas a Outra Administración | Anuncios |
| 2026-10-14 | Edicto_de_cobranza_(2) | 372/2026 | Procedemento Xenérico | Anuncios |
| 2026-04-10 | Bando limpeza fincas | 144/2026 | Procedemento Xenérico | Bandos |
| 2025-01-08 | CANDIDATOS XURADO | 12/2025 | Axendas de Actividades | Anuncios |

No se filtraron anuncios por asunto, categoría o antigüedad. Los avisos que mencionan BOP son publicaciones del propio ayuntamiento en su sede; no se consultó el BOP de Ourense como una fuente municipal integral. El BOP general y la contratación independiente no son feeds del tablón municipal.

## Planeamiento y proyectos

- La ficha de la [Axencia de Protección da Legalidade Urbanística (APLU) para Leiro](https://axenciaurbanistica.xunta.gal/gl/leiro) identifica un PXOM aprobado el 2012-06-25 y enlaza su ficha/documentación. La página fue consultada en la investigación y se usa para comprobar la identidad y aprobación del instrumento.
- [SIOTUGA publica la normativa del PXOM de Leiro](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/LEIRO/documents/27646no000.pdf), con el documento oficial del plan. El adaptador conserva el PXOM como registro de planeamiento; la fecha se registra como fecha de aprobación y no como publicación.
- No se verificó un inventario actual de modificaciones o expedientes urbanísticos municipales. Por tanto, `proyectos.enabled=true` conserva el único instrumento municipal verificado; no representa cobertura exhaustiva de expedientes de planeamiento en curso. No se localizaron datos de geometría de parcelas/actuaciones que puedan añadirse sin inferir coordenadas.

## Acceso y límites

La captura pública del tablón terminó correctamente y no presentó errores ni páginas fallidas. La web municipal indicada por FEGAMP (`http://www.concellodeleiro.com`) tuvo un problema de certificado al probar su variante HTTPS; no se encontró allí un tablón municipal alternativo mejor que la sede oficial. La sede es la fuente municipal de avisos configurada.

Se mantienen `licencias.enabled=false`, `schedule.enabled=false` y `geocode.jitter_missing=false`. No se verificó registro público fiable de licencias concedidas ni calendario municipal pertinente.
