# Huéneja — INE 18097

Investigación y captura pública de solo lectura: 6 de diciembre de 2026.

## Fuentes de anuncios

- Tablón oficial de la sede electrónica Gestiona: https://hueneja.sedelectronica.es/board/ . El sitio municipal lo enlaza como «Tablón de Anuncios». Se leyó con `municipio.gestiona_board.read_board`, conservando los campos publicados: título, fecha de publicación, categoría, procedimiento, expediente, descripción y enlace de vista previa del documento.
- Lista oficial de anuncios del ayuntamiento: https://hueneja.es/participacion/anuncios/ . Tiene tres tarjetas activas, con título, fecha y enlace a su detalle. Se recorren sus enlaces de siguiente página si aparecen; la consulta observada no expuso paginación.
- La ruta antigua https://hueneja.es/ayuntamiento/tablon-de-anuncios-00001 no mostró un listado de avisos y no se trató como una fuente de captura adicional. El tablón electrónico sí está enlazado desde el sitio municipal.

La lectura real se ejecutó mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`. Resultado: 20 filas, 17 del tablón Gestiona y 3 de la lista municipal web, 1 llamada «Mostrar más» de Gestiona y 1 página web consultada; `truncated=false`, estado completo. Se conservan en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Todos los avisos capturados tienen fecha de publicación explícita y normalizada a ISO. En Gestiona, las fechas observadas cubren 2025-01-22 a 2026-12-04; las tres tarjetas de la web datan de 2023-07-11, 2026-02-20 y 2026-03-06. Gestiona publica categoría «Anuncios» y distintos procedimientos, entre ellos procedimiento genérico, elecciones, cierre y liquidación del presupuesto, selecciones de personal/provisión de puestos, licencias de actividad y contrataciones. Los expedientes aparecen cuando el portal los ofrece; varias filas no muestran expediente/fecha fin. La lista web no publica categoría ni procedimiento. La salida compartida marca todos los registros como `pendiente` para clasificación posterior.

No se filtró por tema, palabra, categoría o fecha. Hay avisos no urbanísticos de empleo, elecciones, presupuesto, padrón electoral y contratos, además de anuncios ambientales/urbanísticos. Se consultó el listado entero de la sede, incluyendo su paginador AJAX, y el listado actual de la web. El archivo municipal de noticias es otra sección y no se identificó como tablón oficial de anuncios.

El BOP de Granada es una gaceta provincial general, no un espejo municipal dedicado: queda fuera del conjunto capturado. Puede servir para contexto y edictos legalmente publicados: https://bop.dipgra.es/ . El perfil/plataforma de contratación también es un feed independiente y queda fuera de esta captura. No se contabilizan estas fuentes ajenas al alcance como cobertura faltante.

## Planeamiento, licencias y calendario

La página municipal https://hueneja.es/ayuntamiento/plan-de-ordenacion-urbana/ contiene texto general descriptivo del POU y remite a la sección de transparencia de la sede: https://hueneja.sedelectronica.es/transparency/a6a32f63-ab34-4caf-b731-aeb3003539ce/ . No ofrece una relación fiable de expedientes/instrumentos de planeamiento con datos individualizados y fechas; por eso `proyectos.enabled: false`. Los avisos de planeamiento que se publiquen en los tablones sí se capturan en anuncios. Licencias y calendario permanecen desactivados; no se verificó un registro público de licencias concedidas ni un calendario oficial recurrente. `geocode.jitter_missing` permanece desactivado; no se generan geometrías ni coordenadas.

## Verificación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_hueneja -v`: 2 tests correctos. Cubren un aviso no urbanístico con fecha ISO y URL absoluta, y lectura de dos páginas consecutivas. Captura en vivo correcta, sin páginas fallidas o límites alcanzados.
