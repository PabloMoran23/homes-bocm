# Losar de la Vera: fuentes municipales

## Tablón vigente

- Fuente oficial y captura automatizada: [Tablón de anuncios de la sede electrónica (Gestiona)](https://losardelavera.sedelectronica.es/board/).
- La lectura realizada el 2026-12-06 usó `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`. El lector compartido visitó la portada y cargó una página adicional con «Mostrar más» (1 clic). Resultado: 16 anuncios, `truncated=false` para este tablón vigente.
- Los 16 registros quedaron en `evidence/anuncios.jsonl`; estado de la lectura en `evidence/anuncios_state.json`. Todos se conservaron con `clase: pendiente` y con ID Gestiona derivado de sede y UUID documental.
- Fechas de publicación expresas presentes: 16/16, entre 2025-01-08 y 2026-12-03. Metadatos de origen disponibles incluyen título, descripción, expediente, procedimiento y categoría. Categorías: Empleo Público (3), Ayudas y Subvenciones (9), Anuncios (4). Procedimientos: Subvenciones Solicitadas a Otra Administración (9), Procedimiento Genérico (5), Licencias de Ocupación (2). El lector no encontró campo de fecha de fin ni categoría editorial propia.

## Archivo municipal histórico y alcance pendiente

- El sitio municipal [Tablón de anuncios histórico](https://losardelavera.com/web1/index.php/ayuntamiento/tablon-de-anuncios) presenta tres artículos visibles: bases de adjudicación de barra y discoteca móvil (publicado 2024-05-31), delimitación de UE 7 (2020-04-29) y modificación puntual de Normas Subsidiarias (2020-04-24). La página servida no expone navegación de paginación. Los dos últimos artículos enlazan publicaciones del BOP y documentación técnica.
- Este archivo está alojado en el portal municipal antiguo, separado de Gestiona; no lo fusiona el lector Gestiona usado por la captura. Por tanto, la lectura está completa para el tablón vigente, pero la cobertura conjunta de los avisos históricos del antiguo portal queda parcial y esos tres documentos no están en `anuncios.jsonl`. El enlace se conserva para revisión y eventual integración.
- El [Boletín Oficial de la Provincia de Cáceres](https://bop.dip-caceres.es/) es un boletín provincial general, no un archivo dedicado a Losar de la Vera. No se incorpora como feed municipal; es útil como enlace documental de publicaciones que legalmente aparecen en BOP. La plataforma independiente de contratación queda fuera del alcance.
- Se identificó el [portal municipal antiguo](https://www.losardelavera.com/) y la sede Gestiona enlazada desde él. No se verificó un feed oficial estable de planeamiento: las publicaciones urbanísticas localizadas son avisos puntuales del tablón histórico, no un registro de expedientes de planeamiento. Por eso `proyectos.enabled: false`; no se infieren proyectos ni coordenadas.

## Otras capacidades

- `licencias.enabled: false`: no se verificó un registro público fiable de licencias concedidas.
- `schedule.enabled: false`: no se verificó un calendario municipal de publicaciones periódicas.
- La sede denegó el acceso a la herramienta de navegación consultada, pero respondió con HTTP 200 al lector público local de solo lectura y permitió la captura completa del tablón vigente.

## Verificación local

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_losar_de_la_vera` ejecutó 2 pruebas correctamente. Se cubren un anuncio de empleo no urbanístico, preservación de categoría y enlace documental, así como lectura de una página adicional y deduplicación.
