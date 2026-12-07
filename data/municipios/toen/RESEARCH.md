# Toén: fuentes e cobertura

Verificación realizada el 2026-12-06. La captura local se guardó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Anuncios

- Fuente oficial: [Taboleiro de anuncios de la Sede Electrónica del Concello de Toén](https://concellodetoen.sedelectronica.es/board/). La portada oficial [enlaza el mismo tablón](https://concellodetoen.sedelectronica.es/info.0); se configuró el lector Gestiona compartido con `anuncios.enabled: true`.
- El lector visitó la página inicial y realizó cinco peticiones de «Mostrar máis», hasta completar seis páginas de resultados. La lectura del 2026-12-06 devolvió 111 anuncios distintos y `truncated: false` (`complete: true`). No se aplicaron filtros por tema, categoría ni fecha.
- En los 111 registros hay fecha de publicación, título, URL oficial al documento, expediente, descripción, procedimiento y categoría. Las fechas publicadas abarcan del 2010-09-29 al 2026-12-03. Categorías originales: Axudas e Subvencións (29), Ordenanzas e regulamentos (28), Órganos de goberno (26), Anuncios (10), Orzamento (8), Urbanismo (8), Bandos (1) y Emprego Público (1). Hay 54 procedimientos distintos.
- Los enlaces de documento del listado abren páginas oficiales de vista previa que ofrecen copia descargable y un PDF incrustado; se conserva el enlace de vista previa como `url`. La sede también enlaza «Contratación», pero conduce al catálogo de trámites (`/dossier.2`), no a otro tablón o archivo de anuncios.
- Se revisaron la portada `info.0`, el tablón y las opciones de navegación. «Arquivo» conduce igualmente al catálogo de trámites (`/dossier.1`); no se encontró un archivo histórico público separado del tablón. El listado completo accesible se capturó.
- El [BOP de Ourense](https://bop.depourense.es/portal/?lang=es) es un boletín provincial general, no un espejo municipal dedicado, por lo que queda fuera de esta captura. La contratación también queda fuera si se publica en un servicio de contratación separado; los anuncios de contratación que aparezcan en el tablón sí se capturan.

## Planeamiento / proyectos

- El Concello publica el [inventario de normativa y mapas del PXOM](https://toen.gal/es/pxom/). El adaptador conserva el PXOM como registro de planeamiento independiente del tablón y enlaza los ocho documentos de normativa y los catorce planos zonales publicados en esa página.
- La fecha de aprobación definitiva, 2003-06-30, está corroborada por la [ficha oficial de Toén de la Axencia de Protección da Legalidade Urbanística](https://axenciaurbanistica.xunta.gal/gl/toen), que identifica «PXOM 30/06/2003». La [resolución y documentación del SIOTUGA](https://siotuga.xunta.gal/siotuga/documentos/urbanismo/TOEN/documents/28504no001.pdf) es otra referencia oficial útil.
- Este inventario cubre el planeamiento publicado (normas y planos), no un registro municipal de obras, licencias o ejecución de proyectos. No se halló un feed municipal fiable para estas últimas categorías. `licencias.enabled` y `schedule.enabled` quedan desactivados; no se asigna geometría ni se inventan coordenadas.

## Validación

- `python -m unittest municipio.test_toen`: 2 pruebas correctas. Incluye la extracción del inventario PXOM y una captura Gestiona de dos páginas que contiene una publicación de presupuesto, ajena al urbanismo.
- La prueba de captura exigida se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: `status: ok`, 111 filas, cinco clics y lectura completa. El estado y las filas resultantes se conservaron allí como evidencia.
