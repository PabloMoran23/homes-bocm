# Villanueva Mesía — INE 18188

## Fuentes oficiales y cobertura

- Tablón municipal oficial, alojado en Gestiona: <https://villanuevamesia.sedelectronica.es/board/>. Consultado en lectura pública el 2026-12-06. El lector compartido obtuvo HTTP 200 y recorrió una página, sin clics de paginación: 6 registros, lectura completa según el mecanismo Gestiona. Se capturan todos los registros listados, sin filtros por materia.
- Sede electrónica y navegación: <https://villanuevamesia.sedelectronica.es/info.0>. La sede enlaza el tablón anterior. No se halló un archivo histórico público separado ni una réplica oficial municipal en la Diputación; el tablón visible es la fuente de anuncios. El BOP general de Granada y contratación estatal son publicaciones/servicios generales ajenos a este tablón municipal y no se suman a la captura.
- Página de transparencia municipal citada desde publicaciones oficiales: <https://villanuevamesia.sedelectronica.es/transparency/c7129461-7b84-476d-a57d-df3aa416b938/>. Es un portal de transparencia, no un listado de avisos ni un inventario de planeamiento.
- <https://villanuevamesia.es/> responde con una página “Coming Soon”; no expone un portal municipal de urbanismo o proyectos.

## Captura en vivo

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`:

- Estado: `ok`; 6 avisos, 0 clics, `truncated: false`, `complete: true`.
- Páginas visitadas: primera página del tablón; no había control «Mostrar más» ni páginas adicionales anunciadas.
- Fechas de publicación expresas (ISO): 2025-01-23 (1 aviso), 2026-11-06 (1), 2026-12-04 (4). No se inventan fechas de fin.
- Metadatos de origen conservados: título, descripción, expediente, procedimiento, categoría, URL de documento/preview y fecha de publicación. Los 6 avisos indican categoría «Anuncios». Expedientes/procedimientos: 166/2026, «Licencias de Ocupación» (4 avisos); 45/2026, «Procedimiento Genérico» (1); 137/2024, «Elecciones» (1).
- Incluye publicaciones no urbanísticas como «LISTA_DEFINITIVA_DE_CANDIDATOS_A_JURADO_BIENIO_2025_2026» y «188-VILLANUEVA MESÍA» (descripción: cifras de electores), además de los cuatro documentos sobre adjudicación de la barra-bar navideña.
- Cobertura temporal: el lector recoge el contenido que el tablón presenta actualmente. No se encontró una vista pública de anuncios retirados/archivo histórico; por tanto la lectura completa se refiere al listado visible, no a publicaciones retiradas de la sede.

## Proyectos, licencias y otras opciones

No se verificó un feed municipal fiable de planeamiento ni expedientes/proyectos urbanísticos publicados; `proyectos.enabled: false`. La página oficial separada está en construcción y el portal de transparencia consultado no ofrece un inventario de planeamiento. `licencias.enabled: false` por ausencia de registro verificable; `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villanueva_mesia -v`: 2 pruebas correctas. Cubren la conservación de un aviso no urbanístico, deduplicación y recorrido de una segunda página simulada usando el lector compartido.
