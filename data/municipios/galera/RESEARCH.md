# Galera — INE 18082

## Fuentes municipales y alcance

- [Ayuntamiento de Galera](https://ayuntamientogalera.es/es/) — la portada enlaza
  tanto la sede electrónica como el [Tablón de anuncios](https://galera.sedelectronica.es/board/).
  Ambas rutas llevan al mismo tablón oficial.
- [Tablón oficial Gestiona](https://galera.sedelectronica.es/board/) — HTTP 200,
  tablón de anuncios del Ayuntamiento de Galera. El listado público contiene
  título/documento, expediente, procedimiento, categoría, descripción y fecha de
  publicación. Los títulos enlazan a la vista oficial del documento en
  `https://galera.sedelectronica.es/preview-document/<UUID>`.
- [BOP de Granada](https://bop.dipgra.es/) es el boletín provincial general, no
  una réplica dedicada del tablón municipal. Se excluye de esta captura por el
  alcance solicitado. El Ayuntamiento cita su sede y el tablón como canales
  propios; no se encontró un archivo histórico municipal separado enlazado desde
  la página del tablón. En la página revisada no aparecen controles o enlaces de
  archivo/histórico.

## Captura en vivo

Verificada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con
`manifest._output_dir` fijado a `evidence/`. El lector compartido Gestiona abrió
la URL del tablón y siguió una llamada Wicket «Mostrar más»: **2 páginas de
listado (inicial + 1 continuación), 11 anuncios únicos, 0 errores, complete=true,
truncated=false**. El límite del lector común es 60 continuaciones; no se alcanzó.
La respuesta inicial contenía una continuación y la siguiente respuesta ya no
ofreció otra. El tablero indica el inventario público actual, no se interpreta
como archivo completo de publicaciones retiradas.

La captura incluye las once filas visibles, sin filtrar por materia: 8 con
categoría original «Anuncios», 1 «Órganos de gobierno», 1 «Presupuesto» y 1
«Empleo Público». Hay 11 títulos, 11 enlaces oficiales a documentos y 11
expedientes; los once tienen categoría, procedimiento y descripción. Las fechas
de publicación expresamente mostradas abarcan **2024-03-21 a 2026-12-04**; 11/11
filas tienen fecha. Se conservaron las categorías y procedimientos originales,
por ejemplo «Empleo Público» / «Selecciones de Personal y Provisiones de
Puestos» y «Presupuesto» / «Modificaciones Presupuestarias». La tubería deja las
nuevas filas como `pendiente` de clasificación.

El detalle reproducible está en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`. Los enlaces de registro son las URL públicas
`preview-document` de Gestiona; no se sintetizaron fechas, expedientes ni
adjuntos adicionales. El listado consultado no presenta un selector de archivo,
una lista de publicaciones retiradas o un enlace de histórico. Por ello, la
captura cubre íntegramente el listado que el tablero oficial expuso durante la
lectura, pero no afirma recuperar publicaciones que el tablero ya no muestra.

## Planeamiento, licencias y salida ordinaria

La página de avisos publica asuntos municipales de diversas materias, pero no
constituye un inventario estructurado y fiable de proyectos de planeamiento. La
portada y navegación oficial revisadas no enlazan un feed independiente de
planeamiento con registros y metadatos verificables; no se adoptó el BOP general
ni el portal de contratación como sustituto. Por eso `proyectos.enabled: false`.
No se verificó un registro público fiable de licencias concedidas:
`licencias.enabled: false`. La programación se desactiva y no se aplican
coordenadas ni jitter (`schedule.enabled: false`, `geocode.jitter_missing:
false`).

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python
-m unittest municipio.test_galera -v` — 2 pruebas correctas. Cubren un aviso de
empleo (no urbanismo), conservación de categoría/procedimiento/fecha y recorrido
de una segunda página Wicket con deduplicación. La captura en vivo terminó con
`status=ok`, 11 filas, 1 continuación y listado completo según el marcador de
fin del tablero.
