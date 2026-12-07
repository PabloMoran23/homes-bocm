# Espiel: fuentes y captura

## Fuentes oficiales consultadas

- Tablón municipal en la sede electrónica de Espiel, alojada por EPRINSA / Diputación de Córdoba: <https://sede.eprinsa.es/espiel/tablon-de-edictos>.
- Configuración pública de la sede: <https://apis.dipucordoba.es/apigeneral_node/entities/espiel>. Identifica el esquema `espiel` y el servicio oficial de sede virtual.
- Listado municipal de edictos consultado por el componente público de la sede: <https://espiel-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon/anuncios>. Se pidieron las colecciones vigentes (`pVigentes=S`) y caducadas (`pVigentes=N`), sin filtros de texto, categoría, organismo ni departamento. El cliente público documenta el tamaño y número de página; las relaciones de la respuesta contienen los identificadores y nombres de documentos adjuntos.
- Detalle público de cada anuncio: <https://sede.eprinsa.es/espiel/tablon-de-edictos/edicto/{id}>. Los documentos se enlazan mediante el endpoint municipal oficial `/apisolicitador/secureApp/tablon/documento/{id}`.
- Web municipal: <https://espiel.es/>. Su documentación urbanística enlazada (por ejemplo, el [Plan Municipal de Vivienda y Suelo](https://espiel.es/wp-content/uploads/2021/09/PROYECTO-PLAN-DE-VIVIENDA.pdf)) es material documental, no un registro continuo de nuevos expedientes.

El tablón es una aplicación web pública. Para leer el endpoint oficial se genera la sesión anónima de visitante que usa la propia sede; no se inicia sesión ciudadana ni se envía información municipal. El endpoint de datos y el detalle se consultan mediante GET. No se encontró una lista municipal adicional ni un archivo oficial distinto del listado de anuncios caducados expuesto por el mismo tablón.

## Cobertura y resultado de la captura

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`.

- Página principal visitada: `https://sede.eprinsa.es/espiel/tablon-de-edictos`.
- Listado vigente: página 1 de `https://espiel-ofvirtual.e-admin.es/apisolicitador/secureApp/tablon/anuncios?pNumPag=1&pTamanoPag=50&pVigentes=S` — 7 anuncios.
- Archivo de anuncios caducados: páginas 1–8 del mismo endpoint, con `pVigentes=N` y `pNumPag=1` a `8` — 394 anuncios.
- Páginas del endpoint de anuncios leídas: 9. Respuesta del runner: 401 filas únicas, `truncated=false`, estado `complete=true`.
- Fechas de publicación expresas: 401/401. Rango en el archivo: 2019-01-10 a 2026-11-24; en vigentes: 2025-01-22 a 2026-11-05. Las fechas se normalizaron desde la cadena de fecha del API. No se aportó fecha de fin ni campo de procedimiento por registro.
- Los anuncios conservan título, descripción, emisor, categoría original, ID y URLs de detalle/listado. Se capturaron 409 enlaces a documentos adjuntos; los nombres de archivo y sus IDs vienen en la respuesta del tablón. Las clases de los 401 registros son `pendiente` para clasificación posterior.
- El registro incluye publicaciones de todas las materias, incluidas las categorías de actividad económico-financiera, organización municipal, empleo, medio ambiente, contratación, elecciones, normativa, urbanismo y subvenciones. No se aplicaron filtros.

La captura cubre los dos listados expuestos por el tablón oficial. El BOP de Córdoba general y el perfil o servicio general de contratación son fuentes distintas y no forman parte del tablón municipal; no se usaron para declarar incompleta esta captura. Se conserva el enlace de consulta al [BOP de Córdoba](https://bop.dipucordoba.es/) como fuente provincial útil.

## Planeamiento, licencias y calendario

Se revisó el sitio municipal y se encontraron documentos urbanísticos publicados como archivos, pero no un feed confiable de publicaciones o inventario municipal vigente que justifique crear registros del tipo `proyectos`. Por ello `proyectos.enabled=false`. Las publicaciones urbanísticas que sí aparecen en el tablón se mantienen dentro de la captura íntegra de anuncios. Licencias y calendario quedan desactivados, y `geocode.jitter_missing=false`.

## Evidencia local y validación

- `evidence/anuncios.jsonl`: captura íntegra de los 401 anuncios.
- `evidence/anuncios_state.json`: resumen del runner (`complete=true`, 401 filas, 9 páginas/solicitudes).
- Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_espiel` — 2 pruebas correctas; incluye una publicación no urbanística y recorrido paginado.
