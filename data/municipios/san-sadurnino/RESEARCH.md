# San Sadurniño — INE 15076

Verificación en vivo: 2026-12-06. La captura es de solo lectura y conserva los
anuncios sin clasificación temática.

## Tablón y archivo oficial de empleo

- [Taboleiro de anuncios da Sede Electrónica](https://sansadurnino.sedelectronica.gal/board/)
  — tablón Gestiona municipal. La [página municipal sobre la sede](https://sansadurnino.gal/sede-electronica/)
  enlaza directamente al tablón. El lector compartido Gestiona siguió dos
  solicitudes «Mostrar máis»: **3 páginas**, **21 anuncios** en las categorías
  originales `Anuncios` (11), `Órganos de goberno` (8) y `Emprego Público` (2).
  Se conservaron todos los procedimientos: `Procedemento Xenérico` (6),
  `Convocatoria de O Pleno` (8), `Actividades ou Cursos` (3), `Datos da Vía
  Pública` (1), `Servizos Públicos` (1) y `Seleccións de Persoal e Provisións
  de Postos` (2). Fechas de publicación presentes en los 21: **2025-01-10 a
  2026-12-01**. La fuente identifica título, expediente, procedimiento,
  categoría, descripción y enlace de vista previa; no ofrece fecha de fin en
  este listado.
- La página municipal [Procesos selectivos de persoal](https://sansadurnino.gal/procesos-selectivos-de-persoal/)
  indica que las bases y documentos sucesivos de los procesos deben seguirse
  en `Portal de Transparencia / Institucional / Persoal`. Se incorporó ese
  archivo oficial Gestiona como fuente dedicada de empleo: [Portal de
  Transparencia / Persoal](https://sansadurnino.sedelectronica.gal/transparency/797524e2-a60d-4605-8c76-039db7304d18/).
  El lector recorre las carpetas `1.7.2. OFERTA DE EMPREGO PÚBLICO` y
  `1.7.4. ANUNCIOS EN PROCESOS DE SELECCION`, sus subcarpetas y el control
  «Máis». Visitó **20 páginas HTML** y recibió **1 fragmento Wicket de
  continuación**, con **20 solicitudes Wicket** en total; obtuvo
  **45 documentos**: 22 ofertas de empleo público y 23 anuncios de procesos
  selectivos. El listado da títulos de documentos y su carpeta; no muestra
  fechas de publicación, expediente separado ni procedimiento. Por eso las 45
  fechas quedan vacías. Los enlaces a cada documento sí se conservan.
- El menú municipal también enlaza el archivo completo [Avisos](https://sansadurnino.gal/category/avisos/).
  Se recorrieron sus **39 páginas** y se capturaron **383 publicaciones**, sin
  filtrar por asunto o fecha. Cada ficha enlaza la publicación municipal,
  expone categoría `Avisos`, título, resumen y fecha de publicación. Las 383
  fechas están explícitas en el HTML y abarcan **2016-05-03 a 2026-11-24**. La
  categoría [Avisos Portada](https://sansadurnino.gal/category/avisos-portada/)
  es una selección destacada dentro de este archivo más amplio.
- Unión deduplicada de los tres listados: **449 anuncios** (21 + 45 + 383),
  `truncated: false`, `complete: true`. Se visitaron **62 páginas HTML**
  (3 del tablón, 20 del archivo de empleo y 39 del archivo Avisos), además de
  un fragmento Wicket de continuación, y se realizaron **60 solicitudes de
  continuación/carpeta**. En la salida,
  `origen_fuente` identifica `gestiona_board`, `gestiona_transparency` o
  `web_municipal_avisos`; los 449 quedan `pendiente` para clasificación
  posterior. La página principal de la sede puede redirigir en bucle, pero los
  listados públicos directos respondieron y se recorrieron.

También son útiles el [BOP da Coruña](https://bop.dacoruna.gal/) y el [Perfil de
contratante](https://contrataciondelestado.es/), pero el primero es una gaceta
provincial general y el segundo un servicio de contratación independiente.
No se añaden esos feeds al tablero municipal. Los anuncios municipales del BOP
que el Ayuntamiento refleja en sus listados quedan capturados por los enlaces
del propio tablero.

## Planeamiento y salidas normales

- La ficha oficial municipal [Planeamento urbanístico](https://sansadurnino.gal/pxom/)
  acredita que las **Normas Subsidiarias de Planeamento** aprobadas el
  **1992-03-23** siguen siendo aplicables mientras se tramita el PXOM. Enlaza
  su documentación oficial en [SIOTUGA](https://siotuga.xunta.gal/siotuga/urb).
  La ficha enlaza **79 documentos** del repositorio SIOTUGA, conservados como
  adjuntos del registro del planeamiento vigente.
- La misma ficha documenta el **PXOM**: aprobación inicial acordada el
  **2015-11-07**, publicación en el DOG el **2015-11-30** y exposición pública
  hasta **2016-02-01**. Según la ficha, sigue pendiente de informes sectoriales
  de Augas de Galicia para la aprobación provisional. El DOG enlazado queda
  como documento fuente.
- La captura normal de proyectos contiene esos **2 registros de planeamiento**.
  No se derivan coordenadas de planos ni se inventa una geometría; ambos tienen
  `publication_ready: false`. Las fechas se limitaron a las expresadas en la
  ficha municipal. No se verificó un registro público de licencias concedidas.

## Evidencia y validación

- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: captura local por
  `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a
  `evidence/`. Estado `ok`, **449 filas**, 60 continuaciones/clics combinados y
  captura completa. Fechas explícitas en 404 filas; 45 documentos de empleo no
  exponen fecha en su listado.
- `evidence/proyectos.jsonl`: extracción en vivo de la ficha municipal, **2
  filas**; el registro de las Normas Subsidiarias incluye 79 enlaces SIOTUGA.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
  -m unittest municipio.test_san_sadurnino`: **4 pruebas correctas**, incluidas
  una publicación no urbanística, paginación, metadatos/fechas y documento del
  archivo de transparencia.

`licencias.enabled: false`, `schedule.enabled: false` y
`geocode.jitter_missing: false`. No se inició sesión, no se escribieron sitios
externos y no se sincronizó con bases de datos.
