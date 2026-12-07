# Bedmar y Garcíez: fuentes y captura

## Anuncios oficiales

- Fuente configurada: [tablón de anuncios de la sede electrónica municipal](https://bedmargarciez.sedelectronica.es/board/), una sede Gestiona enlazada desde el portal oficial [bedmargarciez.es](https://bedmargarciez.es/).
- Captura en directo: 2026-12-06, mediante `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`. Resultado `ok`: 5 anuncios, 0 clics de paginación, `truncated: false`, `complete: true`. Evidencia local: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- El tablón presentó una página y cinco filas: convocatoria de plaza de Policía Local (03/12/2026); acta de selección de monitores del Plan Activa-T Joven (24/11/2026); aviso a proveedores (17/11/2026); bando sobre arrendamiento del bar de la piscina municipal (16/11/2026); y edicto de listas cobratorias del tercer trimestre (29/10/2026). Se conservaron título, URL oficial de vista del documento, expediente, procedimiento, categoría y descripción cuando estaban disponibles. Las cinco filas quedaron con `clase: pendiente`.
- Los anuncios no incluyen fecha de fin. El documento está enlazado desde cada fila como vista oficial `preview-document`; no se infirieron fechas ni otros campos ausentes.
- Se visitaron también la página de inicio de la sede (`https://bedmargarciez.sedelectronica.es/info.0`) y el tablón, donde la portada muestra algunos de los mismos avisos. El enlace de menú «Archivo» de la sede se comprobó: lleva a `https://bedmargarciez.sedelectronica.es/dossier.1`, catálogo de trámites sin listado de avisos (`tr` del tablón: 0), no a un archivo histórico del tablón. No se encontró un archivo histórico municipal de anuncios ofrecido junto al tablón.
- La página municipal de [Tablón de Edictos](https://bedmargarciez.es/) sirve de enlace al mismo tablón; no es una lista independiente. El [BOP de Jaén](https://bop.dipujaen.es/) y el perfil del contratante son canales provinciales/servicios separados, por lo que no se incorporan a esta captura municipal.

## Planeamiento y otras fuentes

- Se revisó [Urbanismo en el portal municipal](https://www.bedmargarciez.es/ayuntamiento/urbanismo/): muestra «No hay publicaciones de Urbanismo». No se verificó un inventario municipal público de planeamiento o proyectos, por lo que `proyectos.enabled` está desactivado; no se genera una salida normal de proyectos sin fuente fiable.
- `licencias.enabled` y `schedule.enabled` están desactivados. `geocode.jitter_missing` permanece en `false`.

## Pruebas

- `python -m unittest municipio.test_bedmar_y_garciez` con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`: 2 pruebas correctas. Cubren la conservación de un aviso no urbanístico y la lectura de dos páginas mediante «Mostrar más» en una respuesta determinista.
