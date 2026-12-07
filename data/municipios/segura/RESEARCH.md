# Segura — INE 20070

Verificado el 2026-12-06. El resultado actual es **parcial y bloqueado**: hay una fuente municipal oficial accesible con anuncios, pero no se ha localizado un índice público que permita consultar todos los anuncios municipales de todas las materias.

## Fuentes y alcance

- Archivo municipal oficial de empleo: [https://www.segura.eus/eu/atala/lan-eskaintzak](https://www.segura.eus/eu/atala/lan-eskaintzak). En la lectura del 2026-12-06 redirigió a [https://www.segura.eus/eu/lanpostuak-egonkortzeko-udal-prozesua-2023](https://www.segura.eus/eu/lanpostuak-egonkortzeko-udal-prozesua-2023), página municipal oficial que presenta seis páginas de anuncio bajo «Kontratazioa → Lan eskaintza orokorra». La adaptación sigue el índice accesible y cada página de aviso. No se halló paginación en esta sección durante la captura.
- La web municipal expone estos seis avisos de empleo: «Segurako Udalaren iragarkia - 2022-05-23» (2022-05-23); «Hasierako onarpena. Lanpostuen Zerrenda eta Plantilla Organikoa aldatzea» (2022-05-25); «Segurako Udalaren iragarkia - 2022-06-17-EHAA» (2022-06-17); «Plantilla organikoaren eta lanpostuen zerrendaren aldaketaren behin betiko onarpena» (2022-08-01); «Peoi baten kontratazioa» (sin fecha ISO explícita); y «Kultura-turismo teknikariaren hautaketa prozesuko izengaien behin-behineko zerrenda» (sin fecha ISO explícita). Las fechas proceden del título o contenido municipal; las fechas no acreditadas quedan vacías. Los cuatro primeros exponen un PDF cada uno; el último expone dos PDFs; el anuncio de peón no mostró adjuntos.
- Ejemplo de aviso no urbanístico y archivo: [https://www.segura.eus/eu/orria/peoi-baten-kontratazioa-2022ko-irailak-21](https://www.segura.eus/eu/orria/peoi-baten-kontratazioa-2022ko-irailak-21). La descripción habla de una contratación temporal de peón financiada mediante subvención; no se infiere una fecha ISO del texto «irailak 21» porque no se documenta el año.
- El menú municipal enlaza el [perfil de contratante de Euskadi](https://www.contratacion.euskadi.eus/w32-kpeperfi/eu/ac70cPublicidadWar/busquedaAnuncios?locale=eu). Es el servicio de contratación general, no un tablón municipal dedicado, y queda fuera de esta captura.
- El [tablón general de la Diputación Foral de Gipuzkoa](https://egoitza.gipuzkoa.eus/es/tablon-anuncios) y el [buscador general del Boletín Oficial de Gipuzkoa](https://egoitza.gipuzkoa.eus/es/bog/informacion-normativa/buscar-textos) son feeds de ámbito foral/provincial, no archivos dedicados a Segura. Se mencionan como consultas útiles, pero no se atribuyen al tablón municipal ni se capturan como sustituto.

La exploración del sitio oficial solo expuso la sección anterior como archivo de anuncios identificable; no apareció un tablón general electrónico ni archivo municipal equivalente para normativa, subvenciones, planeamiento y demás materias. Por ello, los seis avisos son una captura parcial y `truncated=true`. La evidencia disponible no permite afirmar cobertura de todas las materias. Se necesita que el Ayuntamiento exponga o indique el índice general del tablón/web de edictos para completar la captura.

No se verificó un feed municipal fiable de proyectos de planeamiento: `proyectos.enabled: false`. La página informativa de urbanismo no acredita por sí sola un registro de publicaciones. `licencias.enabled: false`, `schedule.enabled: false` y `geocode.jitter_missing: false`.

## Captura y evidencia

Captura ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` establecido en `evidence/`.

- URL configurada: `https://www.segura.eus/eu/atala/lan-eskaintzak`.
- 7 páginas HTTP 200 visitadas: el destino del archivo, seguido de las 6 páginas municipales de aviso indicadas arriba. `clicks: 6` cuenta las seis páginas de aviso consultadas tras el archivo.
- Resultado: 6 registros, 6 con categoría de origen «Lan eskaintza orokorra», ninguno con procedimiento publicado identificable; `complete: false` por la falta del índice general, no por un filtro de tema/fecha. Todos quedan `clase: pendiente`.
- Metadatos: 4 fechas ISO documentadas, 2 ausentes; 6 enlaces de aviso y 6 PDFs adjuntos en total. Expediente no publicado en las páginas extraídas. Títulos, descripción disponible y URLs oficiales se conservan.
- Evidencia HTML local en `evidence/source_pages/`; resultado de ejecución en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_segura` pasa 2 pruebas: aviso laboral no urbanístico con fecha y adjunto, y seguimiento de una paginación de dos páginas con deduplicación. La paginación es una fixture determinista; la página oficial observada no ofreció página siguiente.

La captura viva sí obtuvo avisos y las pruebas pasan, pero no puede marcarse como lista porque el acceso comprobado no cubre el tablón general requerido.
