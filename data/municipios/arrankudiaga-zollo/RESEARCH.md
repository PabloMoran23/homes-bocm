# Arrankudiaga-Zollo: anuncios y cobertura oficial

## Fuentes de anuncios

- [Web oficial del Ayuntamiento](https://www.arrankudiaga-zollo.eus/).
- [Archivo municipal del tablón: TablonDocumentos](https://www.arrankudiaga-zollo.eus/TablonDocumentos/Forms/AllItems.aspx). La lectura pública de SharePoint usa la colección [REST TablonDocumentos](https://www.arrankudiaga-zollo.eus/_api/web/lists/getbytitle('TablonDocumentos')/items).
- [Biblioteca municipal complementaria: TablonFicheros](https://www.arrankudiaga-zollo.eus/TablonFicheros/Forms/AllItems.aspx). Se recorre su colección REST junto con TablonDocumentos y se deduplican copias coincidentes por título, fecha de alta y nombre de fichero.
- Revisada también [TablonFirmas](https://www.arrankudiaga-zollo.eus/TablonFirmas/Forms/AllItems.aspx): contiene archivos `acredita_*.pdf` de acreditación/firma, no avisos con título ni una relación pública legible con un aviso concreto. No se convierten en anuncios separados ni se asocian a otros documentos por conjetura.

El portal municipal está alojado en SharePoint y su página de inicio pública entrega una carcasa de webparts; las colecciones REST públicas sí exponen los documentos y se consultan sin autenticación ni escrituras. No se encontró una sede Gestiona. La implementación conserva las listas sin filtrar por asunto. `TablonDocumentos` y `TablonFicheros` no publican campos de categoría, procedimiento, expediente, descripción ni fecha de publicación. Para cada fichero se conservan el título, título en euskera, URL absoluta y fechas de alta/modificación de SharePoint como `fecha_registro` y `fecha_modificacion`; no se presentan esas fechas de alta como fechas oficiales de publicación. No se infiere una fecha desde el nombre del archivo.

## Captura en vivo

Ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.

- Consultadas las listas completas `TablonDocumentos` (110 filas; tres páginas REST) y `TablonFicheros` (4 filas; una página REST). Se visitaron cuatro páginas y se hicieron dos peticiones de continuación (`clicks: 2`).
- Resultado: 114 avisos/documentos únicos tras deduplicar; `complete: true`, sin páginas fallidas ni límite alcanzado. El rango de fechas de alta de SharePoint disponible es `2024-07-09` a `2026-11-10`.
- En las 114 filas hay título, título en euskera, fecha de alta y fecha de modificación. La fuente no aporta fecha explícita de publicación, expediente, categoría, procedimiento ni descripción. Las URLs de los documentos se mantienen como enlaces de adjunto.
- Evidencia local de la ejecución: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

El [Boletín Oficial de Bizkaia](https://www.bizkaia.eus/es/boletin-oficial-de-bizkaia) y la [Plataforma de Contratación Pública de Euskadi](https://www.contratacion.euskadi.eus/) publican avisos de alcance provincial/autonómico o licitaciones en servicios independientes. No son el archivo municipal dedicado y quedan fuera de esta captura.

## Planeamiento y otras coberturas

Bizkaia mantiene el [conjunto de planeamiento urbanístico de Arrankudiaga-Zollo](https://www.opendatabizkaia.eus/es/organizacion/arrankudiaga/catalogo/planeamiento-urbanistico-arrankudiaga), con información global acumulada por periodos y un inventario de núcleos rurales. El propio conjunto advierte que sus datos son orientativos y que los documentos normativos vinculantes obran en archivos municipales, forales y autonómicos; no constituye un inventario fiable de expedientes/proyectos municipales publicados. Por ello `proyectos.enabled: false`. No se verificó un registro público fiable de licencias concedidas (`licencias.enabled: false`).

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_arrankudiaga_zollo` pasa. Las pruebas cubren una notificación no urbanística, una página de continuación y la marca de captura parcial ante un fallo de página.
