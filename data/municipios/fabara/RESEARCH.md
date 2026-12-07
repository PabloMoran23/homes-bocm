# Fabara — INE 50102

Verificación en vivo: 2026-12-06. La captura usa el tablón oficial de la sede
electrónica y el lector compartido Gestiona. No aplica filtros por categoría,
tema ni fecha; las nuevas filas quedan `pendiente` para clasificación posterior.

## Fuentes oficiales y alcance

- Tablón electrónico: <https://fabara.sedelectronica.es/board/>. Respuesta HTTP
  200, sede `fabara.sedelectronica.es`, título de página «Sede Electrónica de
  Fabara - Tablón de anuncios». El menú municipal enlaza el tablón como
  «Tablón de anuncios». Es el feed primario capturado.
- Sede electrónica: <https://fabara.sedelectronica.es/>. Su portada enlaza el
  tablón y muestra una selección de avisos; el listado de anuncios se obtiene
  desde `/board/`, que expuso 10 filas en esta comprobación.
- Web municipal, Urbanismo: <https://ayuntamiento-fabara.com/urbanismo/>. Publica
  una colección estática de documentos, incluidos el PDSU y varios anuncios o
  documentos de obra. No muestra un inventario de expedientes con filas y
  continuidad verificables, por lo que no se trata como feed de proyectos.
- Documento urbanístico municipal listado en esa página:
  <https://ayuntamiento-fabara.com/wp-content/plugins/download-attachments/includes/download.php?id=223>
  (en la página figura como `50102_COT-50-82-276_ORD_Fabara`). El registro autonómico
  del Sistema de Información Urbanística también documenta el PDSU vigente:
  <https://idearagon.aragon.es/archivoSIUa/ConsultaDocumento?CODEXP=CPU-50%2F2021%2F138&FECHA=06%2F05%2F2021>.
- El BOPZ general es un boletín provincial, no un espejo municipal dedicado;
  no se incorpora como fuente de anuncios. Por ejemplo, su propio PDF publica
  que Fabara expone documentación en su sede:
  <https://bop.dpz.es/BOPZ/UploadServlet?ruta=Boletines%5C2025%5C118%5Cbop.pdf>.
  El perfil de contratante u otros servicios independientes tampoco forman
  parte del tablón municipal.

## Captura y metadatos

`municipio.anuncios_runner.update` ejecutado con el manifest Fabara y
`manifest._output_dir = evidence/`. Resultado: estado `ok`, **10 avisos**,
**0 clics de paginación**, `truncated: false` y `complete: true`. Se inspeccionó
una página del tablón: las 10 filas están presentes en su respuesta HTML y no
hay control «Mostrar más» ni una página de archivo enlazada desde el tablón.
La respuesta fuente se conservó como `evidence/fabara-board-source.html`; la
captura normalizada y su estado están en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`.

Las categorías originales suman: Anuncios (4), Órganos de gobierno (4),
Urbanismo (1) y Ordenanzas y reglamentos (1). Hay fecha de publicación explícita
en las 10 filas: entre `2023-07-12` y `2026-11-05`. Las 10 exponen expediente,
procedimiento (`Procedimiento Genérico`), descripción, categoría y enlace oficial
`/preview-document/<uuid>`; ninguna expone fecha de fin. Los enlaces de vista
previa se conservan como URL de origen/documento. La página más reciente incluye
una publicación de Urbanismo; también se conservan avisos de otros temas sin
filtrado. IDs provistos por el lector son estables y únicos por sede y documento.
Una vista previa verificada responde HTTP 200 y contiene un visor PDF con URL
efímera `/preview/pdf/<token>.pdf`; el tablón no ofrece esa URL de adjunto en sus
filas, así que se guarda el enlace estable `preview-document/<uuid>` del anuncio,
desde el que se accede al documento.

La lectura del tablón fue completa para el listado publicado en esta respuesta.
No se encontró un archivo histórico del tablón accesible desde la página ni un
boletín municipal independiente. Esta instantánea no afirma recuperar anuncios
retirados del tablón. El BOPZ general puede ser útil para localizar publicaciones
legales concretas, pero queda fuera del alcance de captura como feed provincial.

## Proyectos, licencias y tareas

La página de Urbanismo es una biblioteca de documentos y formularios, no un feed
completo/estructurado de expedientes de proyectos. Por ello
`proyectos.enabled: false`; la salida normal de proyectos no puede producir una
captura fiable a partir de esa página. El PDSU puede consultarse en la página
municipal y en el registro del Gobierno de Aragón enlazados arriba, sin deducir
de ellos actuaciones o geometrías. No se verificó un registro público completo
de licencias concedidas (`licencias.enabled: false`). No hay horario municipal
de eventos verificado (`schedule.enabled: false`) y
`geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fabara -v`:
  **2 pruebas correctas**. Comprueba un aviso no urbanístico con metadatos y una
  lectura determinista de varias páginas mediante el lector compartido.
- Captura en vivo mediante `municipio.anuncios_runner.update`: **10 avisos**,
  `status=ok`, `truncated=false`.
