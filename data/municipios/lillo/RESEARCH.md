# Lillo — INE 45084

Verificación y captura pública: 6 de diciembre de 2026.

## Tablones y avisos municipales

- [Tablón electrónico oficial Gestiona](https://aytodelillo.sedelectronica.es/board/): HTTP 200. La portada de la sede enlaza el tablón y muestra sus avisos recientes. El listado completo accesible devolvió **8 anuncios**, sin botón «Mostrar más» en esta lectura. El lector compartido Gestiona conserva sus campos originales y usa el UUID del documento para IDs estables.
- [Avisos del Ayuntamiento](https://www.aytodelillo.es/ayuntamiento/avisos): HTTP 200. Es una lista municipal distinta, con **3 entradas** y fechas publicadas. Se recorren sus enlaces de siguiente si aparecen y se visitan las fichas para recuperar descripción y adjuntos. La lista consultada no ofreció paginación; `?start=3` no mostró filas adicionales.
- [RSS oficial de Avisos](https://www.aytodelillo.es/ayuntamiento/avisos?format=feed&type=rss): HTTP 200 y contiene las mismas tres URLs del listado. Se revisó como espejo/archivo expuesto y no se duplica en la salida. No apareció otro archivo de anuncios accesible en la sede o en la sección municipal Avisos.
- El sitio enlaza el [Boletín Oficial de la Provincia de Toledo](https://bop.diputoledo.es/webEbop/). Es el boletín provincial general, por lo que queda fuera de esta captura municipal; no se considera una carencia del tablón. Tampoco se incorporan plataformas generales de contratación.

La captura ejecutada con `municipio.anuncios_runner.update` escribió **11 registros** (8 Gestiona + 3 Avisos), todos con `clase: pendiente`, `truncated: false`, `complete: true`. En el tablón Gestiona se recorrió 1 página, sin llamadas de paginación adicionales; en Avisos se recorrió 1 listado y 3 fichas. El periodo documentado fue **2024-02-12 a 2026-12-02**. Los dos avisos antiguos con texto de muestra se conservaron: la fuente municipal los publica y no se aplican filtros de tema.

Gestiona proporciona título, URL de documento, fecha de publicación, expediente, procedimiento, categoría y descripción; su tabla no expuso fecha de fin. Avisos proporciona título, URL de ficha, fecha de publicación y texto de descripción; no publica expediente ni procedimiento en esa lista y las tres fichas no exponen adjuntos. Los IDs de Gestiona son estables por sede/UUID; los de Avisos son estables por URL canónica. La categoría `Avisos` conserva el nombre de la sección municipal.

No se detectó una réplica oficial del tablón en Diputación. Se comprobó que la ruta `/info.0` de la sede redirige repetidamente y no se usó como fuente: el tablón oficial `/board/` sí respondió públicamente y fue capturado.

## Planeamiento

La página municipal [Urbanismo e Infraestructuras Públicas](https://www.aytodelillo.es/areas-y-servicios/urbanismo/urbanismo-e-infraestructuras-publicas) respondió HTTP 200 y publica las **Normas Subsidiarias de Lillo**, su índice y 12 enlaces rotulados como capítulos, además de planos. El adaptador conserva la ficha como un instrumento y los 13 enlaces normativos publicados, no como 13 proyectos. La fuente repite el PDF `capitulo_03.pdf` en sus filas de capítulos 2 y 3; se conservan ambos rótulos/enlaces como aparecen publicados.

No se encontró una fecha de aprobación explícita en ese inventario ni geometría estructurada vinculada al instrumento. No se asignan fechas ni coordenadas; el registro tiene `publication_ready: false`. Licencias y calendario quedan desactivados, y `geocode.jitter_missing` es falso.

## Evidencia y validación

Evidencia guardada en `evidence/`: HTML del tablón y de planeamiento; HTML y RSS de Avisos; las tres fichas Avisos; `anuncios.jsonl`, `anuncios_state.json` y `proyectos.jsonl`. Estado observado: 11 anuncios, captura completa; 1 instrumento de planeamiento con 13 enlaces documentales.

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_lillo`: 4 pruebas correctas. Cubren la conservación de un aviso no urbanístico, fechas ISO, la paginación del lector Gestiona y una página paginada de Avisos, y la extracción de los documentos de planeamiento sin inventar fecha.
