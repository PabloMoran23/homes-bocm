# Peñas de San Pedro (02060)

## Fuentes de anuncios

- [Tablón oficial Sedipualb@](https://penasdesanpedro.sedipualba.es/tablondeanuncios/default.aspx) y su [RSS oficial](https://penasdesanpedro.sedipualba.es/tablondeanuncios/tablon_rss.aspx). La sede [identifica al Ayuntamiento](https://penasdesanpedro.sedipualba.es/aviso-legal.aspx) como titular. El listado permite consultar todas las áreas; no aplica filtros de área ni tema. El RSS y la lista web se unen por el identificador de anuncio, y se visitan las fichas para recoger descripción, código, exposición y adjuntos.
- [Archivo municipal «Anuncios»](https://penasdesanpedro.es/anuncios/), enlazado desde la web oficial y separado del tablón electrónico. Su página enumera cuatro entradas y cada una tiene una ficha pública, también consultada.
- La web municipal enlaza el [Tablón de Anuncios](https://penasdesanpedro.sedipualba.es/tablondeanuncios/) y el [Perfil del Contratante](https://contrataciondelestado.es/). El perfil lleva a la plataforma independiente de contratación, que queda fuera de esta captura. El [BOP de Albacete](https://www.dipualba.es/bop/) es el boletín provincial general y queda fuera, salvo que se incorpore una publicación a un tablón municipal.

## Captura en esta ejecución

Captura pública y de solo lectura ejecutada con `municipio.anuncios_runner.update`; `manifest._output_dir` apuntó a `evidence/`. El resultado fue `status=ok`, 28 avisos y `truncated=true`. `anuncios_state.json` registra `complete=false`, `rows=28` y 30 saltos entre páginas/fichas. Se marcó parcial por la discrepancia oficial descrita abajo, para que esta captura no retire avisos que no se pudieron consultar.

Se visitaron 31 URLs: el listado del tablón, el RSS, las 24 fichas Sedipualb@, la página del archivo municipal y las cuatro fichas de ese archivo. La lista Sedipualb@ y su RSS devolvieron los mismos 24 anuncios, todos con fecha de publicación documentada entre `2015-02-20` y `2019-04-24`; las fichas aportaron 24 descripciones y 26 adjuntos en total. No se encontró fecha de fin documentada. El archivo municipal añadió cuatro entradas, con una fecha explícita (`2016-06-06`) y descripción en la ficha; los avisos nuevos se mantienen con `clase: pendiente`.

La respuesta HTTP directa del tablón no mostró paginador y terminó en 24 entradas. Durante la investigación, la vista indexada del [inicio de la sede](https://penasdesanpedro.sedipualba.es/default.aspx) sí mostró dos avisos más recientes, fechados `2026-10-08` y `2026-10-21` («Lista provisional de candidatos a jurado para el bienio 2027-2028» y «ELECCION CARGO JUEZ/A DE PAZ TITULAR»), pero esos títulos no aparecieron en la respuesta HTTP directa del inicio, el tablón ni el RSS durante la captura, y no se pudieron abrir sus fichas. Es una discrepancia oficial verificable que deja sin resolver si existe una vista/caché adicional o si el listado directo está desactualizado. Por ello, aunque el estado técnico de los endpoints consultados quedó completo, la cobertura de avisos recientes debe considerarse **parcial** hasta resolver esa discrepancia. No se inventaron IDs, URLs de ficha ni metadatos de esos dos avisos.

La sede muestra un selector de áreas con «Todas las áreas», «General» y «TRANSPARENCIA-GENERAL»; la lectura de la lista base no limita por área. La respuesta no expuso categoría ni procedimiento por aviso. Se conservó título, fecha publicada, código/expediente cuando presente, descripción y adjuntos que las fichas publican. El sistema marca capturas nuevas como pendientes de clasificación.

## Planeamiento y otros feeds

- La página municipal de [Plan de Ordenación Municipal](https://penasdesanpedro.es/plan-de-ordenacion-municipal/) enlaza índice, memorias, planos, normas, catálogo y documentos de modificación/refundición; algunos documentos se alojan en `dipualba.es` o `estaticos.dipualba.es`. Se consideró un inventario municipal fiable de planeamiento y se dejó `proyectos.enabled: true`. El adaptador conserva los enlaces documentales sin inventar fecha, ejecución o geometría.
- No se verificó un registro público fiable de licencias concedidas: `licencias.enabled: false`.
- No se habilitó un calendario fiable de sesiones municipales: `schedule.enabled: false`.

## Evidencia y validación

Las respuestas HTML/XML consultadas y los ficheros `anuncios.jsonl`, `anuncios_state.json` y `anuncios_pages_visited.json` están preservados en `evidence/`. Pruebas deterministas ejecutadas con el intérprete solicitado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_penas_de_san_pedro
Ran 5 tests — OK
```

Las pruebas incluyen un aviso de empleo (no urbanístico), normalización de fecha explícita, deduplicación del RSS/listado y seguimiento de un archivo municipal con dos páginas.
