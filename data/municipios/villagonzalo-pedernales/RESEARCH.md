# Villagonzalo Pedernales — INE 09434

Verificación de fuentes y captura en vivo: 2026-12-06.

## Tablón oficial y cobertura

- [Tablón municipal de la sede electrónica](https://villagonzalopedernales.sedelectronica.es/board/) — HTTP 200. Es la sede oficial Gestiona del Ayuntamiento. Se recorrió la página inicial y su acción «Mostrar más» mediante la llamada Wicket de continuación; el lector compartido recuperó **12 avisos**, un clic de paginación, `truncated: false` y `complete: true`.
- [Web oficial del Ayuntamiento](https://www.villagonzalopedernales.burgos.es/inicio) — su enlace «Tablón de anuncios» apunta al mismo tablón Gestiona, por lo que es un espejo/enlace de la misma fuente, no un segundo inventario.

La captura incluye todas las filas visibles, sin filtrar materia ni categoría. Son 12 filas con fechas de publicación explícitas entre **2025-09-09** y **2026-11-19**. Las categorías de origen son: Anuncios (7), Presupuesto (2), Ayudas y Subvenciones (1), Urbanismo (1) y Ordenanzas y reglamentos (1). Hay avisos no urbanísticos, como el edicto del Registro Civil, candidatos a Tribunal del Jurado, cortes de carretera, presupuesto y subvenciones. La fila Urbanismo es «Anuncio BOCyL aprobación inicial ED SAUI 1», publicada el 2026-11-05.

Para cada fila se guardan el título, URL oficial del documento, UUID Gestiona, fecha de publicación, expediente, descripción, procedimiento y categoría originales cuando están publicados. El ID estable se deriva del host de la sede y del UUID del documento. Los cuatro registros del expediente 455/2026 se conservan como cuatro publicaciones/documentos distintos, con sus respectivas categorías. No se asignan fechas de fin ausentes ni metadatos inferidos.

La página de inicio de la sede muestra una selección breve, mientras que `/board/` expone el tablón con «Mostrar más»; por eso la captura se ancla al tablón completo. No se encontró enlace a un archivo histórico independiente en la sede ni en la web municipal inspeccionada. No se afirma que el tablón actual incluya anuncios ya retirados.

## Fuentes próximas que no forman parte del tablón

- [Boletín Oficial de la Provincia de Burgos](https://bopbur.diputaciondeburgos.es/) publica el boletín provincial general; no se ingiere como feed municipal separado. Algunos documentos del BOP ya aparecen como publicaciones propias en el tablón municipal y se conservan allí.
- [Perfil de Contratante](https://contrataciondelestado.es/) es un servicio de contratación separado y no un tablón municipal dedicado. La web municipal enlaza además la [Central de Contratación de la Diputación de Burgos](https://central.burgos.es/); esas licitaciones no se mezclan con los avisos del tablón.

No se verificó un inventario municipal consultable y fiable de proyectos de planeamiento independiente del tablón. Por ello `proyectos.enabled: false`; los avisos urbanísticos del tablón sí se capturan junto con el resto. Licencias y calendario quedan desactivados, y `geocode.jitter_missing` es falso.

## Evidencia y validación

La captura se ejecutó en local mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. `evidence/anuncios.jsonl` contiene las 12 filas y `evidence/anuncios_state.json` confirma `complete: true`, un clic y 12 filas. También se preservaron la respuesta inicial del tablón, la respuesta de paginación Wicket, el resultado del paso y el inventario de páginas visitadas en `evidence/`.

Validación determinista: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villagonzalo_pedernales` — **3 pruebas correctas**, que cubren la configuración INE/provincia/comunidad, la extracción de un aviso no urbanístico con sus metadatos y la unión de avisos de más de una página.
