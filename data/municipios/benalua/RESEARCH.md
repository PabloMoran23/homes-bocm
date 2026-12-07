# Benalúa — INE 18027

Verificación en vivo y captura local: 5 de diciembre de 2026.

## Anuncios oficiales

- Tablón Gestiona: <https://benalua.sedelectronica.es/board/>. HTTP 200; el
  lector compartido `municipio.gestiona_board.read_board` recorrió la página
  inicial y no encontró botón «Mostrar más» (0 clics). La página exponía 1
  anuncio activo. El enlace «Tablón de anuncios» de la web municipal
  (<https://www.benalua.es/ayuntamiento/tablon-de-anuncios-00001>) redirige a
  este mismo tablón; no es una segunda fuente.
- Archivo municipal «Anuncios»:
  <https://www.benalua.es/participacion/anuncios/>. HTTP 200; contiene una
  entrada y no muestra controles de paginación. Se siguió el detalle oficial
  <https://www.benalua.es/participacion/anuncios/Adjudicacion-carpa-municipal-2023/>.
  Esta lista se incluye junto al tablón; el lector recorre todos los enlaces de
  paginación que aparezcan y sigue cada detalle publicado, sin filtros por tema.
- No se encontró un archivo histórico dentro del tablón Gestiona. La sección
  «Anuncios» de Participación es el archivo municipal expuesto y fue consultada.
  El perfil de contratante (<https://www.benalua.es/ayuntamiento/perfil-del-contratante/>),
  las plataformas de contratación independientes y el BOP general de Granada
  son feeds separados, no tablones municipales ni archivos dedicados de éste,
  por lo que no se incorporan a esta captura. No se halló un espejo adicional
  del tablón alojado por Diputación.

## Captura y metadatos

La captura ejecutó `municipio.anuncios_runner.update` con
`manifest._output_dir = evidence/`. Resultado: **2 anuncios**, estado
`complete: true`, `truncated: false`, 0 clics de paginación. Se recorrieron 3
páginas de fuente en total en esta lectura: la página Gestiona, el índice
municipal de Anuncios y el detalle del anuncio archivado.

1. «07. Anuncio de Información Pública Tablón de Edictos», documento Gestiona
   `0eb4e2f4-c60d-4263-8074-f6a53904fb47`, expediente `690/2026`, procedimiento
   «Licencias Urbanísticas», categoría «Anuncios», descripción «Anuncio de
   información pública. Calificación ambiental.», publicado **2026-11-13**.
   No se expuso fecha de fin ni expediente adjunto en la ficha. La URL del
   documento individual se conserva en `url`.
2. «Adjudicacion carpa municipal 2023», categoría «Anuncios», publicado
   **2023-07-05** según su detalle. La página expone «Descargar en PDF» y «ver
   PDF». El primero enlaza a un recurso PDF municipal; el segundo apunta a una
   URL de sede con parámetro temporal que, durante la captura, devolvió el
   tablón. Se conservan ambos enlaces tal como se publicaron. No presenta
   número de expediente ni procedimiento en la ficha.

No se filtraron anuncios por tema: la ficha Gestiona corresponde a calificación
ambiental y la entrada del archivo municipal a una adjudicación. Los HTML
consultados, `anuncios.jsonl` y `anuncios_state.json` están preservados en
`evidence/`.

## Planeamiento y otras fuentes

La página municipal de Plan de Ordenación Urbana
(<https://www.benalua.es/ayuntamiento/plan-de-ordenacion-urbana/>, HTTP 200)
expone un único archivo titulado «PLAN DE ORDENACIÓN URBANA DE BENALÚA (de
Prueba)»; el propio título indica que es de prueba y no acredita un instrumento
vigente, aprobado o un feed de expedientes. La página de Ordenanzas
(<https://www.benalua.es/ayuntamiento/ordenanzas/>) también rotula su único PDF
«de prueba». No se inventan registros de proyectos ni se trata el texto
descriptivo como aprobación. Por eso `proyectos.enabled: false` y las licencias
permanecen desactivadas. `schedule.enabled` y `geocode.jitter_missing` también
son `false`.

## Validación

Con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:

- `-m unittest municipio.test_benalua -v`: 2 pruebas correctas.
- Regresión Gestiona: aviso no urbanístico de empleo, fecha y expediente
  preservados; una respuesta simulada con botón «Mostrar más» recorrió la
  segunda página.
- Regresión del archivo: aviso de empleo incluido en la unión de fuentes y
  recorrido de una segunda página de índice simulado.
- Captura en vivo mediante `anuncios_runner.update`: `status: ok`, 2 filas,
  sin truncamiento.
