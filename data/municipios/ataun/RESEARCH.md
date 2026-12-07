# Ataun — código INE 20015

## Fuentes oficiales comprobadas

- [Tablón de exposición pública de la sede electrónica de Ataun](https://erakunde.egoitza.gipuzkoa.eus/?De=01515) — sede alojada por la Diputación Foral de Gipuzkoa y enlazada desde «Exposición pública» en la sede municipal. En la lectura del 2026-12-06 la página respondió y confirmó en euskera que no había expedientes en exposición («Ez da espedienterik aurkitu»). Se considera una lista vacía confirmada, no un fallo de acceso.
- [Convocatorias públicas de Ataun](https://erakunde.egoitza.gipuzkoa.eus/WAS/CORP/LLEHautaketaProzesuakWEB/concursosAytos/015?idioma=es) — lista oficial municipal de empleo público. Se siguieron sus cinco enlaces de detalle: identificadores 5961, 5962, 5963, 6087 y 6594. Las cuatro primeras convocatorias indican periodo de inscripción 2023-03-25–2023-04-26; el detalle 6594 indica publicación en BOG 2024-04-25 y periodo 2024-05-06–2024-05-31. Los detalles enlazan los PDF de bases/documentos y, para el expediente 2024/ILAK/0001, el BOG y el BOE.
- [Ordenanzas municipales](https://www.ataun.eus/eu/orria/ordenantzak) — archivo oficial de 15 documentos, incluyendo ordenanzas fiscales, reglas de ayudas al euskera, animales, deporte y tráfico, y enlaces directos a publicaciones específicas del BOG. Se conserva cada documento de la lista; no se rastrea el BOG general.
- [Reglamentos municipales](https://www.ataun.eus/eu/orria/arautegiak) — un documento publicado, reglamento de ayuda domiciliaria.
- [Presupuesto municipal](https://www.ataun.eus/eu/orria/udalaren-aurrekontua) — presupuesto general de 2026.
- La web municipal mantiene cuatro [páginas de empleo del proceso de estabilización](https://www.ataun.eus/eu/orria/egonkortze-prozesuak): personal de servicios múltiples, administración de biblioteca, auxiliar administrativo de secretaría y limpieza. Se visitaron las cuatro páginas enlazadas desde esa sección. Sus 15 PDF se añadieron a los cuatro anuncios OPE correspondientes, con deduplicación por ID del expediente; se conservaron sus URLs de página y descripciones cuando estaban publicadas.

La web municipal también enlaza [ordenanzas](https://www.ataun.eus/eu/orria/ordenantzak), [reglamentos](https://www.ataun.eus/eu/orria/arautegiak) y [presupuestos](https://www.ataun.eus/eu/orria/udalaren-aurrekontua) como archivos publicados. La ruta `/eu/orria/ordenantzak/1` devuelve el mismo archivo de 15 documentos, por lo que no se cuenta como una página adicional. La sección de noticias municipal es actualidad general, no una lista de anuncios administrativos; la sección de planeamiento no expone un inventario verificable de proyectos con registros normalizables.

## Captura y cobertura

Captura local en `evidence/` mediante `municipio.anuncios_runner.update` el 2026-12-06. Se visitaron 14 páginas: el tablón de exposición (1), lista OPE (1), sus detalles (5), los archivos de ordenanzas/reglamentos/presupuesto (3) y las páginas de empleo municipal (4). Resultado: 22 anuncios únicos, `truncated: false`, todos pendientes de clasificación por el pipeline.

- 5 anuncios de empleo público, incluidos procedimientos, periodos explícitos de inscripción, enlaces oficiales a sus páginas y adjuntos disponibles.
- 17 registros de archivos municipales: 15 ordenanzas, un reglamento y el presupuesto 2026. Se conservan como adjuntos todos los documentos enlazados. Nueve llevan fecha de publicación documentada en la ruta oficial del PDF del BOG: 2025-12-09, 2024-12-20, 2024-12-18, 2024-11-22, 2024-06-05 (dos documentos), 2023-12-13, 2014-04-08 y 2013-04-05. Las publicaciones en PDF alojadas solo en Ataun no aportan fecha completa verificable y se dejan sin fecha.
- En los cinco detalles OPE, solo el expediente 2024/ILAK/0001 documenta la fecha de publicación 2024-04-25. Los otros cuatro documentan el mismo intervalo de inscripción de 2023, sin fecha de publicación explícita en esos detalles. No se convierte la fecha del pie global de la sede ni el año del nombre del fichero en fecha del anuncio.
- El tablón de exposición pública actual se leyó y confirmó vacío. No contiene anuncios vigentes en la fecha de captura; el resultado global no está vacío porque las listas y archivos oficiales enlazados sí publican los 22 registros anteriores.

## Límites y fuentes relacionadas

- El [Boletín Oficial de Gipuzkoa](https://egoitza.gipuzkoa.eus/es/tablon-anuncios) general no se rastrea como feed: es provincial y no un archivo dedicado a Ataun. Solo se conserva un PDF del BOG cuando la página municipal o la convocatoria municipal lo enlaza directamente como documento de ese registro.
- La página municipal enlaza el [perfil general de contratación de Euskadi](https://www.contratacion.euskadi.eus/informazio-orokorra-kontratatzailearen-profila/webkpe00-kpeperfi/eu/), que es un servicio de contratación separado, no una lista municipal de anuncios ni un archivo del tablón. No se incorpora ese feed.
- No se encontró un inventario municipal fiable de proyectos de planeamiento. `proyectos.enabled` queda en `false`; `licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` también quedan en `false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_ataun` — 3 pruebas pasaron, incluidas un aviso de empleo no urbanístico y la navegación de una lista paginada.
- `municipio.anuncios_runner.update` con `manifest._output_dir = evidence/` — `status: ok`, 22 filas, 14 páginas/solicitudes, `truncated: false`; `evidence/anuncios_state.json` confirma `complete: true`.
