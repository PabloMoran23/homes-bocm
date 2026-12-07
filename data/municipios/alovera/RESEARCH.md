# Alovera — INE 19024

Verificación en vivo: 7 de diciembre de 2026 (captura del runner: 2026-12-06T23:41:29Z).

## Tablón municipal

- [Tablón oficial de la Sede Electrónica de Alovera](https://alovera.sedelectronica.es/board/): sede Gestiona, accesible públicamente. Su primera respuesta devuelve 10 anuncios y el control oficial «Mostrar más» carga el resto mediante AJAX de Wicket. No usa `?page=N` para paginar.
- El runner y el lector compartido `municipio.gestiona_board.read_board` recorrieron la lista: 13 peticiones AJAX adicionales (14 respuestas del listado en total), 131 anuncios deduplicados, `truncated: false` y `complete: true`. Se llegó al final confirmado por el propio paginador. La lista accesible incluye documentos históricos; no se encontró un enlace a otro archivo separado.
- Los 131 registros conservan título, URL oficial de vista del documento, expediente, categoría, procedimiento, descripción e ID del documento. Los 131 llevan fecha explícita de publicación, entre **2015-05-27** y **2026-12-01**; la fuente no expone fechas de fin. Las URL de registro son `https://alovera.sedelectronica.es/preview-document/<UUID>`; los avisos se dejan con `clase: pendiente` para clasificación posterior.
- Categorías originales: Ordenanzas y reglamentos (48), Empleo Público (27), Órganos de gobierno (25), Anuncios (24), Ayudas y Subvenciones (5), Urbanismo (1) y Presupuesto (1). No se filtra por tema. La prueba cubre un anuncio de empleo y la paginación AJAX entre dos páginas.
- Evidencia local de la captura solicitada: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. La captura fue de solo lectura.

La portada oficial de la sede enlaza al mismo tablón. No se halló un segundo tablón municipal ni un espejo dedicado de la Diputación; el [BOP general de Guadalajara](https://boletin.dguadalajara.es/boletin/) y el perfil de contratación son servicios separados y no se usan como sustitutos del tablón. El ayuntamiento también explica en su [guía de audio-actas](https://alovera.es/informacion/guia-de-usuario-para-acceder-a-las-audio-actas-del-pleno-de-alovera/543/) que las publicaciones se consultan en la sede.

## Proyectos y licencias

La [página municipal de Urbanismo](https://alovera.es/alovera-areas/urbanismo/39/) describe el POM vigente desde 2007 e informa de trámites y tasas; no ofrece un inventario estructurado de expedientes de planeamiento ni de licencias concedidas. La Junta de Castilla-La Mancha mantiene información y cartografía de [planeamiento municipal](https://urbanismo.castillalamancha.es/planeamiento) y un [registro administrativo de PAU y entidades urbanísticas](https://urbanismo.castillalamancha.es/registros), pero no se verificó allí un feed completo y actualizado de proyectos municipales activos: el registro cubre clases concretas de inscripción y advierte que parte de la documentación anterior a 2019 debe solicitarse a la Dirección Provincial. Por ello `proyectos.enabled: false` y `licencias.enabled: false`; los anuncios urbanísticos sí quedan incluidos en el tablón general.

No se verificó un feed oficial de agenda municipal ni geometría fiable asociada a estos registros. `schedule.enabled: false`; no se altera la geocodificación de elementos sin coordenadas (`geocode.jitter_missing: false`).

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_alovera -v`: 2 pruebas correctas.
- Captura en vivo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` fijado en `evidence/`: `status: ok`, 131 filas, 13 clics, sin truncamiento. Todas quedaron pendientes de clasificación.
