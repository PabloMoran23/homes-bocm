# Campezo / Kanpezu — investigación de fuentes

## Anuncios

Lectura pública verificada el 2026-12-06. La web municipal expone dos archivos titulados como tablones oficiales. Se recorrieron todos los paneles de año y se conserva la unión de sus avisos, sin selección por asunto ni fecha:

- [Tablón de anuncios del Ayuntamiento de Campezo](https://www.kanpezu.eus/ayuntamiento/tablon-de-anuncios-ayuntamiento-campezo/): ocho paneles (2019–2026), 320 entradas visibles; 318 documentos/avisos únicos tras deduplicar enlaces con el mismo título. Incluye asuntos de empleo, ordenanzas, subvenciones, hacienda, acuerdos, planeamiento y otros.
- [Tablón de anuncios de la Administración general](https://www.kanpezu.eus/ayuntamiento/tablon-de-anuncios-de-la-administracion-general/): cuatro paneles (2015, 2016, 2018 y 2019), 13 avisos únicos, incluidos avisos de otras administraciones que el propio tablón publica. El archivo usa párrafos en varios años; el lector los recorre además de las listas HTML.

La captura en `evidence/anuncios.jsonl` contiene 331 registros con ID único y adjuntos; `evidence/anuncios_state.json` confirma `complete: true`, sin páginas fallidas ni límite alcanzado. El lector solicitó las dos páginas oficiales. Diez registros traen fecha de publicación y fecha de fin expresas, convertidas a ISO; no se infieren fechas desde la ruta de los archivos ni desde el panel anual. Hay expediente visible en 34 registros. La web del tablón no ofrece campos de categoría o procedimiento (quedan vacíos), ni texto descriptivo en todos los avisos. Se conservan el título, las URL de origen y del documento, los adjuntos, el texto disponible y el año de archivo. No se halló un segundo listado de avisos municipales independiente en las páginas municipales revisadas.

Las copias de documentos BOTHA enlazadas desde los tablones se conservan como adjuntos. El [BOTHA general](https://www.araba.eus/botha/) y el [perfil municipal del contratante](https://www.kanpezu.eus/ayuntamiento/perfil-del-contratante/) son referencias útiles, pero no son archivos dedicados del tablón municipal y no se consultan como feeds paralelos. La [Gaceta municipal](https://www.kanpezu.eus/servicios/gaceta-municipal/) ofrece un archivo de números de una revista municipal informativa, no un registro oficial de anuncios; por eso sus artículos no se mezclan con los avisos oficiales.

## Planeamiento / proyectos

El Ayuntamiento enlaza el [micrositio del PGOU, fase 4](https://sites.google.com/view/pgoucampezo/faseak-fases/4-fasea-fase-4) desde el tablón municipal. La página acredita la fase de aprobación inicial y expone 31 documentos públicos enlazados. Se mantiene una fila de proyecto/planeamiento con esos documentos. La fuente no da una fecha publicable verificable ni geometrías vinculadas, así que ambas quedan vacías y `publication_ready` permanece en `false`.

Se revisaron además [Planeamiento urbanístico](https://www.kanpezu.eus/ayuntamiento/planeamiento-urbanistico/) y [Gestión urbanística](https://www.kanpezu.eus/ayuntamiento/gestion-urbanistica/). La información municipal sobre normas subsidiarias y formularios de licencias no constituye un inventario verificable de actuaciones o licencias concedidas. Por ello licencias y agenda quedan desactivadas; no se publica una cobertura de licencias.

## Validación local

- `python -m unittest municipio.test_campezo`: cuatro pruebas correctas con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`: 331 filas, estado completo, cero truncamientos.
- Pruebas cubren un aviso de empleo (no urbanismo), paneles de archivo múltiples, los dos listados oficiales, deduplicación, fechas explícitas y documentos públicos del PGOU.
