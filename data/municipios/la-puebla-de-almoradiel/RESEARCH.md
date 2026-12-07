# La Puebla de Almoradiel: fuentes de anuncios

## Fuentes oficiales capturadas

- [Tablón de anuncios de la sede electrónica Gestiona](https://lapuebladealmoradiel.sedelectronica.es/board/): lectura completa con `municipio.gestiona_board.read_board`; 29 anuncios visibles, 2 peticiones «Mostrar más», sin límite ni fallo.
- [Documentos Municipales](https://lapuebladealmoradiel.es/categoria/documentos-municipales/): archivo de 24 páginas.
- [Bandos](https://lapuebladealmoradiel.es/categoria/documentos/bandos/): archivo de 4 páginas.
- [Empleo](https://lapuebladealmoradiel.es/categoria/empleo/): archivo de 3 páginas.
- [Ordenanzas Municipales](https://lapuebladealmoradiel.es/categoria/documentos/ordenanzas-municipales/): archivo de 6 páginas.
- [Perfil del Contratante](https://lapuebladealmoradiel.es/categoria/perfil-del-contratante/): archivo de 2 páginas.

La portada oficial enlaza estas categorías bajo Ayuntamiento. Se recorrieron todas las páginas numeradas y se visitó cada publicación única para conservar el texto disponible y sus adjuntos. Los registros duplicados entre las categorías del mismo WordPress se unieron por URL estable. Los avisos de urbanismo se mantienen junto a todos los demás; no se aplican filtros de tema, tipo o fecha. Cada fila conserva su URL de publicación, URL del archivo, categoría editorial original cuando aparece, y adjuntos enlazados.

## Captura en vivo

El 2026-12-07 se ejecutó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`:

- 29 avisos del tablón Gestiona y 421 publicaciones únicas de los cinco archivos web: 450 registros en total.
- 463 páginas/peticiones de lectura contabilizadas: 1 carga inicial del tablón, 2 peticiones AJAX, 39 páginas de archivo y 421 páginas de detalle.
- Estado `complete: true`, `truncated: false`; no hubo páginas fallidas ni bucles.
- Los 450 registros tienen fecha explícita: rango observado 2012-10-01 a 2026-12-04. Las fechas se guardan en ISO `YYYY-MM-DD`.
- El tablón conservó expediente, procedimiento, categoría y descripción cuando estaban publicados. El archivo web conservó las categorías editoriales y el contenido/adjuntos disponibles; hay 420 descripciones y 420 filas con adjuntos web enlazados.
- `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` son la salida del runner. `evidence/source_pages/index.json` registra 461 respuestas HTML guardadas (carga inicial, 39 archivos y 421 páginas de publicación); no hubo fallos de descarga.

## Límites de cobertura

No se encontró otro tablón municipal o boletín municipal independiente. El sitio municipal enlaza el BOP de Toledo, pero su boletín general provincial no es una fuente exclusiva del municipio y queda fuera de esta captura. El perfil del contratante incluido es el archivo municipal dedicado; no se consulta por separado una plataforma general de contratación.

No se verificó un feed o inventario municipal fiable de proyectos de planeamiento: la sede pública expedientes/anuncios, pero no ofrece un registro específico y mantenido de instrumentos o proyectos. Por ello `proyectos.enabled` queda en `false`; los anuncios y publicaciones de urbanismo que aparecen en las fuentes capturadas sí se conservan en anuncios. Licencias y agenda quedan desactivadas, y no se inventan coordenadas.
