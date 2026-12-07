# Outes: fuentes e cobertura

## Anuncios

Captura pública y de solo lectura ejecutada el 2026-12-07 mediante `municipio.anuncios_runner.update`. El resultado en `evidence/anuncios_state.json` declara `complete: true`; se capturaron 408 avisos deduplicados y quedaron pendientes de clasificación por el pipeline.

Fuentes oficiales incluidas:

- [Taboleiro de anuncios del Concello](https://www.outes.gal/gl/anuncios). La lista usa `?page=N` aunque no muestra controles de paginación en el HTML. Se recorrieron las páginas 1–4 (100, 100, 100 y 96 entradas) y la página 5 vacía del mismo tablón confirmó el final: **396 registros**, con fechas expresas entre 2019-12-04 y 2026-11-25. Hay título y fecha en las 396 entradas, descripción en 391 y enlaces a documentos/recursos en 373. La página no publica categoría, procedimiento, expediente ni fecha fin en las fichas del listado; esos campos quedan vacíos. No se asignó una categoría editorial.
- [Taboleiro da sede electrónica de Outes](https://outes.sedelectronica.gal/board/). La sede confirma 10 avisos en la primera página y presenta el botón «Máis». Se consultó su llamada AJAX Wicket con la misma sesión: devolvió 2 avisos adicionales y sustituyó el paginador por un `div` oculto, confirmando el fin. Total: **12 registros**, fechas 2024-01-15 a 2026-12-04. La sede proporciona título, expediente, procedimiento, categoría original, descripción y fecha de publicación en los 12. Categorías originales: Anuncios (10), Orzamento (1), Emprego Público (1). No publica fecha fin ni adjuntos directos en las filas. El identificador y enlace de vista previa del documento se conservan.

La unión contiene **408** registros: las fuentes no presentaron coincidencias exactas de título y fecha que requiriesen colapsarse. Los IDs se derivan de la URL pública del aviso o de la identidad del documento en la sede. Las fechas solo se convierten a ISO cuando la página documenta una fecha. La captura bruta preservada en `evidence/` contiene las cuatro páginas de archivo con avisos, la quinta página vacía, la página inicial de la sede y su respuesta AJAX.

La [guía provincial de sedes electrónicas](https://entidadeslocais.dacoruna.gal/sxc/es/index.html) identifica `https://outes.sedelectronica.gal` como sede de Outes. No se encontró allí un tercer tablón Outes independiente. Se enlaza ocasionalmente al [BOP de A Coruña](https://bop.dacoruna.gal/), pero el BOP general y las plataformas de contratación independientes no son el tablón municipal y no se agregan como fuentes separadas. Sus enlaces que figuran en las fichas del Concello se conservan como adjuntos/recursos.

## Planeamiento

Se mantiene el proyecto municipal normal: el [Concello publica el PXOM vigente](https://www.outes.gal/gl/pxom) y sus documentos enlazados. La ficha oficial de [SIOTUGA/Xunta](https://siotuga.xunta.gal/siotuga/urb) identifica el código 15062 y el Plan xeral de ordenación municipal de Outes, aprobado el 2011-01-11. El adaptador publica un registro vigente con la fecha explícita de aprobación y enlaza los documentos del PXOM; no inventa fecha de publicación ni coordenadas. Sin geometría de expediente verificada.

No se verificó un registro público municipal de licencias concedidas; `licencias.enabled` queda en `false`. `schedule.enabled` y `geocode.jitter_missing` también quedan en `false`.

## Verificación

- Captura en vivo: `evidence/anuncios.jsonl` (**408**), `evidence/anuncios_state.json` (`complete: true`). El estado registra cinco paginaciones: cuatro del archivo web y una llamada AJAX de la sede.
- Evidencia de páginas: `evidence/outes-web-anuncios-page-01.html` a `page-05.html`, `evidence/outes-sede-board.html`, `evidence/outes-sede-ajax-01.xml` y las páginas PXOM.
- Proyecto normal: `evidence/proyectos.jsonl` (**1** PXOM vigente).
- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_outes` (**4 pruebas, OK**), incluyendo aviso no urbanístico y paginación.
