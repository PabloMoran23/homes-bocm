# Lecrín — INE 18119

Verificación en vivo: 2026-12-06. La captura pública se hizo con el lector
Gestiona compartido y el runner `municipio.anuncios_runner.update`.

## Fuentes oficiales y alcance

- [Tablón electrónico de Lecrín](https://lecrin.sedelectronica.es/board/) — HTTP
  200. Se consultó el listado completo «Todos», no se aplicó filtro por categoría
  ni por fecha. Expuso cuatro filas, sin enlace «Mostrar más» ni paginador. El
  selector ofrece Todos, Anuncios, Ayudas y Subvenciones, Bandos, Empleo Público,
  Ordenanzas y reglamentos, Órganos de gobierno, Presupuesto y Urbanismo; se
  capturó Todos. No es un archivo histórico. No se encontró una opción ni enlace
  público de archivo/expirados en el tablón o en la portada de la sede.
- [Portada de la sede](https://lecrin.sedelectronica.es/info.0) — HTTP 200; enlaza
  el tablón y muestra una selección de avisos recientes. Se usó como página de
  descubrimiento, no como sustituto del listado completo.
- [Web oficial del Ayuntamiento](https://nuevo.eslecrin.es/) — HTTP 200. Sus
  noticias, categorías y páginas informativas no identifican un segundo tablón
  oficial. [Urbanismo](https://nuevo.eslecrin.es/urbanismo) ofrece formularios y
  una [carpeta pública de Google Drive «PGOU, Planeamiento y varios»](https://drive.google.com/drive/folders/1nU05tu3wY0kpl-hPFhKWiC69nPukmo38?usp=sharing);
  lista «Adaptacion parcial NNSS Lecrín», «Ordenanza AFO» y «Revisión NNSS
  Lecrín», todos con fecha de modificación mostrada como 2024-09-23. Es un grupo
  estático de documentos, sin un inventario verificable de proyectos/expedientes
  publicados; esas fechas de modificación no se interpretan como fechas de
  publicación. Por eso `proyectos.enabled: false`.
  El feed RSS general y las páginas [Empleo](https://nuevo.eslecrin.es/empleo) y
  [Bolsa de empleo](https://nuevo.eslecrin.es/bolsa-de-empleo-2) son contenido
  web informativo, no un tablón o gaceta dedicado.
- La sede enlaza un portal de transparencia, revisado en
  https://lecrin.sedelectronica.es/transparency; no se encontró allí un listado
  público alternativo de anuncios. El [BOP de Granada](https://bop.dipgra.es/)
  es el boletín provincial general y la Plataforma de Contratación del Sector
  Público es un servicio de contratación separado: no se incorporan a esta
  captura municipal. Se anotan como enlaces útiles, no como huecos del tablón.

## Captura y cobertura observada

El runner guardó cuatro anuncios, cero clics de paginación y `truncated: false`
(`complete: true` para el listado vigente expuesto por el tablón). No se obtuvo
un archivo histórico público; la completitud no afirma una recuperación de
anuncios retirados del tablón. Las cuatro filas incluyen título, UUID documental,
URL oficial `preview-document`, expediente, procedimiento, categoría,
descripción y fecha de publicación explícita. No había fecha final en las filas.
Las páginas de documento responden HTTP 200 y muestran una vista PDF incrustada.
Los documentos quedan enlazados mediante su URL oficial de vista en cada fila.

| Fecha de publicación | Título | Expediente | Procedimiento | Categoría | Descripción |
| --- | --- | --- | --- | --- | --- |
| 2026-11-05 | 119-LECRÍN | 13/2026 | Padrón Municipal de Habitantes | Anuncios | CENSO ELECTORAL A 01.10.2026 |
| 2026-09-22 | _BANDO FORMACION CERE | 139/2026 | Elecciones | Anuncios | B A N D O SOBRE FORMACIÓN DEL CENSO ELECTORAL DE NACIONALES DE PAÍSES DE LA UNIÓN EUROPEA (UE) RESIDENTES EN ESPAÑA PARA LAS ELECCIONES MUNICIPALES A CELEBRAR EL 23 DE MAYO DE 2027 |
| 2025-01-29 | LISTA DEFINITIVA CANDIDATOS TRIBUNAL DEL JURADO | 114/2024 | Elecciones | Anuncios | LISTA DEFINITIVA CANDIDATOS TRIBUNAL DEL JURADO PERIODO DE VIGENCIA HASTA EL 31 DE DICIEMBRE DE 2026 |
| 2024-07-08 | ANUNCIO ALCALDIA BOLSA DE TRABAJO | 178/2022 | Selecciones de Personal y Provisiones de Puestos | Empleo Público | BOLSA DE TRABAJO PLAZA DE AGENTE VIGILANTE NOTIFICADOR |

Los registros conservan las categorías y procedimientos originales. El pipeline
los marca `clase: pendiente`; no se asignó una clasificación editorial.

## Evidencia y validación

- Captura del runner: `/home/pablo/.local/state/homes-luna-municipios/jobs/lecrin/1/workspace/evidence/anuncios.jsonl` y `anuncios_state.json`.
- Instantáneas HTML públicas del tablón y de la portada: el mismo directorio,
  `source-board.html` y `source-home.html`; `source-board-selector.xml` conserva
  la respuesta pública del selector de categorías.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_lecrin` — 2 pruebas correctas: preservación de un aviso de padrón no urbanístico y recorrido de una segunda página Wicket.

Licencias, agenda y planificación automática quedan desactivadas; no se
geocodifican documentos ni se inventan coordenadas. `geocode.jitter_missing` es
false. No se escribieron servicios externos.
