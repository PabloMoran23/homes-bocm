# San Isidro (Alicante): anuncios y cobertura de fuentes

## Fuentes oficiales consultadas

- [Tablón electrónico de la sede municipal (Gestiona)](https://sanisidro.sedelectronica.es/board/): lector compartido Gestiona. La lectura del 2026-12-06 recorrió la página inicial; ofreció 4 avisos activos y no expuso botón «Mostrar más» ni archivos anteriores en el tablón.
- [Archivo municipal «Tablón de anuncios»](https://sanisidro.es/category/tablon-de-anuncios/): paginación pública hasta la página 12. Se visitaron sus 12 páginas y se incorporaron las entradas enlazadas.
- [Archivo municipal «Edictos»](https://sanisidro.es/category/comunicado-alcaldia/edictos/): archivo específico de edictos; recorrido con sus páginas públicas (incluido el enlace de página siguiente). Se visitaron 14 páginas de esta sección.
- La [ordenanza municipal de administración electrónica](https://sanisidro.es/docu/ORDENANZA-DE-ADMINISTRACION-ELECTRONICA.pdf) establece el tablón de edictos electrónico. La web y la sede son publicaciones municipales dedicadas; no se incluyó el BOP de Alicante general ni servicios provinciales/de contratación independientes.
- [Plan General Estructural](https://sanisidro.es/plan-general-estructural/): ofrece documentación del plan, pero no se verificó un inventario estructurado y mantenido de proyectos/actuaciones municipales. Por eso `proyectos.enabled` queda en `false`; el documento de planeamiento puede consultarse en la fuente oficial. No se verificó un registro público de licencias.

## Captura

Captura local solicitada: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.

- Resultado: 128 filas, `truncated: false`, `complete: true`; 4 proceden del tablón Gestiona y el resto de los archivos del sitio municipal, deduplicados por URL/identidad estable. Se recorrieron 1 página del tablón actual y 26 páginas de archivo (12 de Tablón y 14 de Edictos).
- Fechas de publicación registradas cuando la fuente las mostraba explícitamente: 128; intervalo observado 2014-07-02 a 2026-12-03. Las cuatro filas Gestiona conservan expediente, procedimiento «Contrataciones» o «Licencias de Actividad» y categoría «Anuncios». Las entradas web conservan título, URL de origen, extracto disponible y fecha; el archivo público lista las entradas por título y fecha.
- No se filtraron entradas por tema o fecha. Cada fila nueva quedó marcada `pendiente` para clasificación posterior. La captura del archivo web no sigue a los documentos de cada entrada: se conservan los enlaces de cada aviso y los campos/adjuntos que aparecen en las páginas de listado; los PDF enlazados dentro de las páginas individuales no forman parte del HTML del archivo.
- No se detectaron errores de páginas ni topes durante la lectura. El tablón Gestiona actual expone solo los cuatro avisos vigentes; para publicaciones anteriores se usó el archivo municipal dedicado.

Prueba determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_san_isidro`.
