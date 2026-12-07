# Pazos de Borbén: fuentes e captura

## Tablón municipal

Fuente oficial consultada: [Taboleiro de anuncios da sede electrónica](https://pazosdeborben.sedelectronica.gal/board), publicado por la sede Xestiona esPublico del Concello. La portada [Inicio](https://pazosdeborben.sedelectronica.gal/info.0) enlaza al tablón; este ofrece la lista completa y el control «Máis» de paginación Wicket. La captura usa el tablón dedicado, no limita por materia, categoría ni fecha y sigue todas las páginas accesibles. Cada registro conserva título, fecha de publicación documentada, expediente, categoría, procedimiento, descripción y enlace oficial del documento. Los enlaces de documento son vistas previas oficiales que pueden abrir el archivo publicado.

Captura local verificada: 27 anuncios, 3 páginas (página inicial y 2 cargas «Máis»), 2 llamadas de paginación, `truncated=false` / `complete=true`. Los 27 anuncios exponen fecha de publicación y expediente; los 27 exponen descripción. Las categorías originales fueron «Emprego Público» (14) y «Anuncios» (13). Los procedimientos originales se preservan tal como los entrega la sede. Fechas de publicación observadas: 2024-09-26 a 2026-12-02. El muestreo incluye empleo y avisos generales; no se aplican filtros temáticos. La salida completa de evidencia quedó en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` durante la captura solicitada.

La sede muestra los anuncios vigentes en su tablón público; no se encontró enlace a un archivo histórico de anuncios expirados. La captura representa la lista que la fuente ofrece públicamente en el momento de lectura. El ayuntamiento también publica documentos y noticias en su [web institucional](https://pazosdeborben.gal), pero no se identificó allí un segundo tablón oficial o archivo exhaustivo independiente. El [BOPPO](https://boppo.depo.gal/) es el boletín provincial general, fuera del alcance de este feed municipal; no se informa su omisión como brecha del tablón. Los avisos que el propio municipio coloca en su tablón quedan incluidos, aunque el título remita a BOPPO u otra entidad.

## Planeamiento y otros feeds

La sede ofrece trámites de Urbanismo e Vivenda, pero no se verificó un inventario o feed público, actual y completo de expedientes de planeamiento. La referencia municipal encontrada a las Normas Subsidiarias de 1993 no es un feed de publicaciones. Por ello `proyectos.enabled=false`; la cobertura del adaptador es el tablón de anuncios, no un registro de proyectos urbanísticos. `licencias.enabled=false` y `schedule.enabled=false` permanecen desactivados.

## Implementación y validación

`municipio/adapters/pazos_de_borben.py` analiza filas del tablón y continúa las páginas AJAX con sesión y cookies. IDs estables derivan del host oficial y UUID del documento. Los nuevos registros quedan como pendientes de clasificación mediante la configuración del pipeline. No se consultan ni escriben servicios externos distintos de las páginas oficiales públicas.

Pruebas deterministas ejecutadas con el intérprete de la tarea: `python -m unittest municipio.test_pazos_de_borben` (2 pruebas, OK). Incluyen un aviso no urbanístico, la preservación de categoría/procedimiento/fecha y paginación de más de una página.
