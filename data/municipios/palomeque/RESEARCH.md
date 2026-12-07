# Palomeque — INE 45127

## Fuentes de anuncios verificadas

La captura consulta la unión de estas publicaciones oficiales municipales, sin
filtros por tema, categoría o antigüedad:

- [Tablón de anuncios del Ayuntamiento](https://ayuntamientodepalomeque.es/tablon-de-anuncios): página municipal pública con un anuncio enlazado a un PDF.
- [Archivo de Bandos y notas informativas](https://ayuntamientodepalomeque.es/ayuntamiento/bandos): categoría Joomla con paginación pública. La captura siguió las cuatro páginas del archivo (`?start=15`, `?start=30`, `?start=45`) y visitó cada uno de los 60 avisos enlazados. Incluye avisos de empleo, servicios, elecciones, contratación y otros asuntos.
- [Área de Empleo y desarrollo local](https://ayuntamientodepalomeque.es/areas-mun/empleo-y-desarrollo-local): el índice enlaza 23 páginas municipales de ofertas, convocatorias y programas. Se visitan todas las páginas enlazadas sin seleccionar por título o fecha. Dentro de ellas, [Ofertas de empleo](https://ayuntamientodepalomeque.es/areas-mun/empleo-y-desarrollo-local/ofertas-de-empleo) y [Convocatorias de empleo](https://ayuntamientodepalomeque.es/areas-mun/empleo-y-desarrollo-local/convocatorias-de-empleo) exponen seis documentos y una referencia municipal adicional.
- [Tablón de la sede electrónica de Palomeque](https://palomeque.sedelectronica.es/board/): sede Gestiona enlazada desde la sección municipal [Sede electrónica](https://ayuntamientodepalomeque.es/gestiones-y-tramites/sede-electronica?id=51). Se lee con `municipio.gestiona_board.read_board`; la lectura recuperó la página completa del tablón.

El Boletín Oficial de la Provincia de Toledo y el [Perfil del contratante municipal](https://ayuntamientodepalomeque.es/gestiones-y-tramites/perfil-del-contratante/perfil-del-contratante) son enlaces útiles, pero son publicaciones/servicios generales separados. El BOP no es un archivo municipal dedicado y el perfil de contratación no es el tablón municipal; por tanto, no se incorporan a esta captura ni se consideran huecos del tablón. No se encontró una réplica municipal adicional alojada por la Diputación.

## Captura y cobertura

Captura en vivo realizada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. Resultado: **94 avisos**, 94 IDs únicos, `truncated: false` y `complete: true`. Se visitaron 89 páginas: 1 tablón web, 4 páginas del archivo Bandos, 60 detalles de Bandos, el índice de empleo, 22 páginas enlazadas del área de empleo y 1 página Gestiona. Dos páginas de empleo ya estaban dentro de esas 22; una página de detalle de empleo se comparte con el archivo Bandos. No hubo errores de página ni límites alcanzados. La unión no encontró duplicados exactos entre las fuentes en esta lectura.

Disponibilidad observada en los 94 avisos:

- Fecha de publicación explícita: 70 avisos, entre `2019-07-04` y `2026-12-01`. Se convirtió `26/09/19` a `2019-09-26`; para avisos sin fecha publicada se dejó el valor vacío. No hay fechas de fin acreditadas.
- Categoría original: 94 avisos (`Bandos y notas informativas`, `Tablón de anuncios`, `Empleo y desarrollo local`, `Ofertas de empleo`, `Convocatorias de empleo`, `Empleo Público` y `Anuncios`).
- Expediente y procedimiento: 4 avisos del tablón Gestiona.
- Descripción: 73 avisos. Adjuntos: 88 avisos, con enlaces HTTP(S) absolutos.
- El tablón Gestiona aportó 4 avisos en la página leída, incluidos dos de empleo público y dos del procedimiento del Juzgado de Paz. Se conservan sus categorías, procedimientos, expedientes y fechas originales; todos los registros quedan `pendiente` para clasificación posterior.

Los documentos y páginas HTML consultados se conservaron en `evidence/source-pages/`; la salida verificable de la captura está en `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/source-pages/capture_index.json`. El índice contiene las URL visitadas y los errores encontrados (ninguno).

## Planeamiento y otros registros

La sección municipal de [Medio ambiente y Urbanismo](https://ayuntamientodepalomeque.es/areas-mun/medio-ambiente-y-urbanismo) indica que rigen las Normas Subsidiarias y que no existe un POM vigente. La sección enlaza documentos de tramitación del POM, incluido un informe de 2022 que describe la falta de aprobación inicial y plantea estudiar su sustitución. Esos documentos son antecedentes estáticos, no un registro fiable y actualizado de proyectos urbanísticos municipales. Por eso `proyectos.enabled: false` y `licencias.enabled: false`; la captura de anuncios anterior sí conserva los avisos urbanísticos que aparezcan en las listas oficiales. No se publica un horario de actualización (`schedule.enabled: false`) ni se generan coordenadas.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_palomeque`: 2 pruebas correctas. Cubren una notificación no urbanística, la paginación, la unión deduplicada con Gestiona y fechas ISO.
- Captura en vivo: `status: ok`, 94 avisos, 88 páginas adicionales contabilizadas como `clicks`, `truncated: false`.
