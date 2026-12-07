# Atxondo — INE 48091

Verificación en vivo: 2026-12-06. La captura queda **parcial/bloqueada**: la
sede electrónica oficial termina en autenticación y el tablón no puede leerse
sin acceso autenticado. Se capturan además los listados oficiales públicos de
empleo, ordenanzas y convocatorias plenarias; ese resultado parcial no se marca
completo.

## Anuncios oficiales

- [Web municipal en castellano](https://www.atxondo.eus/es-ES/Paginas/default.aspx)
  — HTTP 200. La portada y navegación pública no identifican un tablón o
  archivo de anuncios.
- [Inventario público de listas SharePoint](https://www.atxondo.eus/es-ES/_api/web/lists?$select=Title,RootFolder/ServerRelativeUrl&$expand=RootFolder)
  — HTTP 200, 31 listas, una página OData, sin `nextLink`. No hay una lista
  de tablón/edictos entre las listas expuestas. Se guardó la respuesta original
  en `evidence/public-sharepoint-lists.json`.
- [Sede electrónica: Mi Ciudad](https://egoitza.atxondo.eus/es-ES/Mi-Ciudad/)
  — la petición pública termina en la página oficial de acceso
  `https://egoitza.atxondo.eus/_layouts/15/iam/loginforms.aspx?...` (HTTP 200,
  formulario «Acceso a la Sede Electrónica»). No se enviaron credenciales ni se
  intentó acceder a contenido protegido. La página recibida se preservó en
  `evidence/official-sede-entry.html`.
- [Entidad local Atxondo en Euskadi.eus](https://www.euskadi.eus/entidad-local/atxondo/web01-a2tokiad/es/)
  confirma el enlace oficial `www.atxondo.eus`. La propia web municipal señala
  la sede `egoitza.atxondo.eus` en su lista pública `Enlaces Header` (HTTP 200,
  evidencia en `evidence/public-header-links.json`).

La búsqueda de la navegación y de las listas públicas no reveló una réplica
municipal de anuncios. El [Boletín Oficial de Bizkaia](https://www.bizkaia.eus/es/bob/resultados)
es útil para consultar publicaciones provinciales, pero es el boletín general,
no un tablón o archivo de edictos dedicado a Atxondo; no se mezcla con esta
captura ni se declara incompleto por omitirlo. El perfil de contratante
autonómico es también un servicio separado y queda fuera de esta captura.

## Listados oficiales públicos incluidos

- [Ofertas de empleo](https://www.atxondo.eus/es-ES/que-necesito/Empleo/Paginas/default.aspx)
  — HTTP 200, una página con 9 PDF, incluidos documentos de 2026, 2019 y 2015.
  Se capturan todos bajo su categoría de origen `Ofertas de empleo`, sin filtrar
  por año ni asunto.
- [Normativa municipal](https://www.atxondo.eus/es-ES/Ayuntamiento/Normativa/Paginas/default.aspx)
  — HTTP 200, una página con 13 PDF de la sección `Ordenanzas`. Se conservan
  todos los enlaces y años mencionados en los títulos; esos años no se
  reinterpretan como fechas de publicación.
- [Plenos municipales](https://www.atxondo.eus/es-ES/Ayuntamiento/Plenos_municipales/Paginas/default.aspx)
  — HTTP 200. La página actual enlaza convocatorias de 2026 y el archivo de
  `Años anteriores` con páginas de 2020, 2019 y 2018. Se recorrieron las 4
  páginas accesibles (sin paginación adicional) y se capturaron 12 PDF bajo la
  categoría `Convocatorias`. Las fechas completas de reunión indicadas en los
  títulos se conservan como `fecha_reunion`; no se confunden con fechas de
  publicación.
- [Subvenciones y ayudas](https://www.atxondo.eus/es-ES/que-necesito/Subvenciones/Paginas/default.aspx)
  — HTTP 200, contenido explicativo y enlace al trámite para asociaciones, sin
  listado de anuncios ni documentos de convocatorias en esa página.
- [Perfil del contratante](https://www.atxondo.eus/es-ES/que-necesito/Perfil-Contratante/Paginas/default.aspx)
  enlaza al servicio de contratación separado; queda fuera del alcance indicado
  para la captura.

Los documentos de normativa son el archivo municipal dedicado de ordenanzas,
no se sustituyen por el BOB general. Las páginas de empleo y convocatorias se
tratan como listados oficiales de publicaciones. El lector recorre todos los
PDF enlazados en esas fuentes, conserva títulos/URLs/categorías originales y
deduplica por URL documental estable.

## Captura y límites

`anuncios.board_url` apunta al acceso oficial de la sede electrónica. La
ejecución solicitada de `municipio.anuncios_runner.update` usó
`manifest._output_dir = evidence/`. Visitó la portada y catálogo SharePoint,
el acceso de la sede, las páginas de empleo y ordenanzas, y la página plenaria
con sus tres archivos históricos enlazados. Resultado: **34 registros** (9
empleo, 13 ordenanzas, 12 convocatorias), todos `clase: pendiente`, con
`complete: false`/`truncated: true` porque la sede no permite leer el tablón.
Hay 12 fechas de reunión explícitas en formato ISO y un intervalo de empleo con
inicio/fin ISO; no se documentaron fechas de publicación en los listados. Los
PDF se enlazan directamente; no se deducen expediente o fecha de publicación.
El detalle de páginas, HTTP, recuentos, estado y metadatos está en
`evidence/capture_result.json`; `anuncios.jsonl`, `anuncios_state.json` y las
páginas HTML originales se preservaron en `evidence/`. La búsqueda pública del
tablón sigue pendiente por la barrera de autenticación; los 34 registros son
unión parcial de los archivos oficiales accesibles, no una captura completa.

## Planeamiento

- [HAPO de Atxondo](https://www.atxondo.eus/eu-ES/udal-sailak/Hirigintza/Orriak/hapo-2022.aspx)
  — HTTP 200. Página municipal específica del plan con enlaces a documentación
  de presentación, preavance y aprobación inicial. Conserva el feed de
  proyectos habilitado, separado de los anuncios. La consulta del inventario
  SharePoint de páginas por título HAPO respondió sin filas; el adaptador usa la
  página oficial como registro del instrumento, sin fabricar fechas,
  expediente ni coordenadas. El material enlazado no ofrece geometría de
  proyectos verificable.

No se verificó un registro público de licencias concedidas. Por eso
`licencias.enabled` y `schedule.enabled` son `false`, y
`geocode.jitter_missing` es `false`.

## Validación

- `python -m unittest municipio.test_atxondo -v` con el intérprete solicitado:
  3 pruebas pasan. Cubren la conservación de un anuncio de subvenciones con
  categoría/procedimiento originales, fechas solo cuando vienen explícitas,
  deduplicación, recorrido de varias páginas OData y señal de truncamiento si
  falla una página.
- Captura en vivo mediante `municipio.anuncios_runner.update`: 34 registros,
  `truncated: true`; cobertura **bloqueada** por la redirección del tablón
  oficial al inicio de sesión. Evidencia local en `evidence/`.
