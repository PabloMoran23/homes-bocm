# Busot: fuentes oficiales y cobertura

## Tablón de anuncios

Fuente principal: [Tablón de anuncios de la sede electrónica de Busot](https://busot.sedelectronica.es/board/). Es una sede Gestiona y se captura con `municipio.gestiona_board.read_board`; el manifest fija `anuncios.enabled: true` y esa URL oficial en `anuncios.board_url`. La identidad del adaptador del portal es `municipio.adapters.busot:BusotAyuntamientoAdapter`.

La web municipal enlaza además [Anuncios y Edictos](https://busot.sedelectronica.es/board/975040b6-f59b-11de-b600-00237da12c6a/) y [Bandos Municipales](https://busot.sedelectronica.es/board/974e6d5e-f59b-11de-b600-00237da12c6a/). Son vistas oficiales de categorías del mismo tablón Gestiona, no feeds independientes. Se comprobaron ambas: Anuncios y Edictos devolvió 28 registros en 2 páginas y Bandos 1 registro en 1 página; sus IDs estaban todos en el tablón principal. Por ello la captura usa la lista general, que ya contiene la unión, en vez de añadir duplicados.

Lectura real del 7 de diciembre de 2026: 202 registros, 10 pulsaciones «Mostrar más» (11 páginas HTTP en total), `truncated: false`. Las 202 publicaciones llevan fecha de publicación explícita, entre 2013-05-21 y 2026-12-04. El listado aporta título, expediente, procedimiento, categoría, descripción y URL de previsualización del documento para los 202 registros. El identificador Gestiona estable combina sede y UUID de documento. El lector compartido conserva las categorías/procedimientos originales, no filtra por tema y asigna `clase: pendiente`.

Categorías originales observadas: Ordenanzas y reglamentos (72), Órganos de gobierno (48), Ayudas y Subvenciones (32), Anuncios (28), Empleo Público (13), Presupuesto (8) y Bandos (1). Esto incluye empleo, normas, subvenciones y publicaciones de otros temas sin filtrar. La lista muestra tanto documentos recientes como registros históricos; no se encontró un archivo municipal separado más amplio.

La web municipal identifica como enlaces del tablón los feeds anteriores. El [portal de transparencia de Busot](https://transparenciabusot.diputacionalicante.es/informacion-general/atencion-al-ciudadano/) también remite a la sede y al tablón municipal. El [BOP de Alicante](https://sede.diputacionalicante.es/consultas-edictos/) es un boletín provincial general, no un archivo dedicado a Busot, y queda fuera de esta captura. También se excluye el perfil/servicio provincial de contratación: no es el tablón municipal. Son enlaces útiles para búsquedas externas de anuncios publicados legalmente en esos canales, pero no se consideran feeds municipales incompletos.

## Planeamiento y licencias

Se revisó la sección municipal [Urbanismo](https://busot.es/publica/concejalias/urbanismo/) y el índice municipal [Tablón de Anuncios](https://busot.es/publica/). El material local visible de Urbanismo es informativo y de trámites (por ejemplo, tasas y formularios), no un inventario o feed fiable de expedientes de planeamiento. Las publicaciones urbanísticas que se publiquen en el tablón quedan capturadas allí como anuncios generales. No hay un feed de proyectos verificado para el flujo normal de proyectos; por eso `proyectos.enabled: false`. Tampoco se verificó un registro público completo de licencias: `licencias.enabled: false`. No se infieren fechas ni geometrías.

## Evidencia y validación

La captura del runner está en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; los HTML de evidencia de las páginas de origen consultadas se guardan en `evidence/busot-*.html`. El estado indica 202 filas y lectura completa. Pruebas deterministas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_busot` (2 pruebas correctas), cubriendo una publicación de empleo y la paginación Gestiona.
