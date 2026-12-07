# Jimena de la Frontera: fuentes oficiales

## Tablón municipal

- Fuente capturada: [Tablón de anuncios de la sede electrónica municipal](https://jimenadelafrontera.sedelectronica.es/board/).
- La web municipal identifica esa sede como su sede electrónica y remite allí los anuncios oficiales: [web del Ayuntamiento](https://www.jimenadelafrontera.es/), por ejemplo la noticia municipal de subvenciones enlaza directamente documentos alojados en la sede.
- El tablón es Gestiona. Se ha configurado el lector compartido, que recupera las páginas adicionales mediante el botón **Mostrar más** y conserva los registros sin filtrar por materia.
- La página del tablón inspeccionada no ofrece un enlace o selector de archivo histórico. El listado observado tenía el botón de paginación, que se siguió hasta que la sede indicó el final; por tanto, el capture cubre la lista pública expuesta en la lectura, no una colección histórica que no se ofrece en esa página.
- No se ha encontrado otra lista municipal oficial independiente que publique avisos del Ayuntamiento. El [Tablón Electrónico de Anuncios y Edictos de Diputación de Cádiz](https://sede.dipucadiz.es/web/sede/tablon-electronico-de-anuncios-y-edictos) es un tablón provincial general, sin sección o archivo dedicado a Jimena identificado durante esta revisión. Se menciona como enlace útil, pero no se mezcla aquí el contenido provincial general. El [BOP de Cádiz](https://www.bopcadiz.es/) es el boletín provincial general; el servicio independiente de contratación tampoco forma parte de este tablón municipal.

## Captura local

Lectura de `municipio.anuncios_runner.update` ejecutada el **2026-12-07** con `manifest._output_dir = evidence/`.

- Estado: `ok`, completa; 10 avisos, 1 petición de «Mostrar más», sin errores ni truncamiento.
- Páginas/peticiones: `https://jimenadelafrontera.sedelectronica.es/board/` y una petición AJAX de continuación Gestiona; la segunda respuesta confirmó que no quedaban más resultados.
- Fechas de publicación expresas en la fuente: desde **2024-07-08** hasta **2026-12-04**. La fuente no mostró fecha de fin para estos registros.
- Se conservaron título, URL de previsualización, expediente, procedimiento, categoría, descripción y fecha cuando estaban publicados. La sede ofreció esos campos en los 10 resultados. Los 10 quedaron como `pendiente` para clasificación posterior; no se filtró por categoría. Hay resoluciones de subvenciones, documentos sobre la puja de la Zambombá, presupuesto, bando y oferta de empleo público. Los documentos separados de bases y anexos se preservan como avisos individuales con sus IDs de documento Gestiona.
- Evidencia guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Planeamiento y otras fuentes

- Se deja `proyectos.enabled: false`: la fuente municipal de transparencia indica que Jimena dispone de Normas Subsidiarias y remite a la [consulta de planeamiento de la Junta de Andalucía](https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf), pero eso proporciona documentación de planeamiento y no un inventario verificable de publicaciones o expedientes municipales en curso. El [portal municipal de transparencia](https://jimena.cumpletransparencia.es/Jimena/Ordenacion/planes-de-ordenacion-urbana-y-publicacion-del-plan-general-d) repite esa referencia; no se infieren proyectos ni fechas de esa documentación estática.
- `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` se mantienen en `false`.
- Se verificó el código INE **11021**, provincia **Cádiz** y comunidad autónoma **Andalucía**.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_jimena_de_la_frontera` ejecutó 2 pruebas correctamente. Incluyen un aviso no urbanístico y paginación con la unión de avisos de más de una página.
