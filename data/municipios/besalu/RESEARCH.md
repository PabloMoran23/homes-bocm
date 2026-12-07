# Besalú: fuentes y captura

## Fuentes oficiales consultadas

- [Tauler d’edictes de Besalú (e-tauler AOC)](https://tauler.seu.cat/inici.do?idens=1701950006): la página municipal [Edictes](https://besalu.cat/seu-electronica-2/tauler-danuncis/edictes/) indica que desde el 12-03-2018 publica los edictos en este enlace. El tablero es una instancia dedicada a Besalú (código de entidad AOC `1701950006`), alojada por el Consorci AOC. La aplicación usa una API JSON pública `https://tauler.seu-e.cat/api/edictes?ens=1701950006&locale=ca&page=N`; `page` es cero-based. Se leyeron todas sus páginas, sin filtro de categoría, estado o asunto.
- [Archivo municipal de edictes](https://besalu.cat/seu-electronica-2/tauler-danuncis/edictes/): la página histórica municipal sigue exponiendo los documentos enlazados, anteriores al cambio al e-tauler. Se incorporan los enlaces del propio archivo y se deduplican por URL. No se añade el BOP general, DOGC general ni el perfil independiente de contratación como feeds municipales.
- [Informació urbanística municipal](https://besalu.cat/informacio-urbanistica-2/): ofrece el POUM y modificaciones urbanísticas, con enlaces a edictos/documentos municipales. Para el marco vigente remite al [Registre de planejament urbanístic de Catalunya (RPUC)](https://territori.gencat.cat/ca/01_departament/05_plans/02_registre_de_planejament_urbanistic_de_catalunya/). La adaptación conserva como proyectos los documentos enlazados del índice municipal; no infiere fase, fecha ni geometría.
- La sede-e municipal también publica el [Tauler d’edictes i anuncis](https://seu-e.cat/ca/web/besalu/govern-obert-i-transparencia/accio-de-govern-i-normativa/accio-de-govern-i-grups-politics), pero el vínculo oficial del ayuntamiento lleva al e-tauler ya capturado. Las otras secciones de transparencia y la normativa urbanística no se presentan como tablones paralelos.
- El perfil de contractant enlaza a la Plataforma de Serveis de Contractació Pública. Es un servicio de contratación separado, por lo que se menciona como referencia y queda fuera de esta captura de tablón.

## Implementación

`BesaluAyuntamientoAdapter.read_anuncios` une el API público del tablero dedicado con los enlaces del archivo municipal anterior a marzo de 2018. La unión se deduplica por ID estable: identidad de entidad y `id_edicte` para e-tauler, URL para el archivo. Los IDs no dependen de fechas ni títulos mutables. Cada aviso conserva su URL de detalle, página de origen, categoría y tags de origen; las fechas se normalizan solo cuando la fuente las da. Los adjuntos usan la URL pública estable de información documental AOC con su UUID, no una URL S3 firmada de vida corta. No se fija categoría editorial ni procedimiento si la fuente no los proporciona.

## Captura en vivo

Ejecutada el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` apuntando a `evidence/`. Resultó `status=ok`, 677 avisos: 460 registros API y 217 entradas del archivo municipal (172 enlaces y 45 avisos de texto). Se visitaron las 46 páginas API. Se guardó la respuesta de cada página API, los detalles accesibles, el 403 del detalle y el HTML del archivo en `evidence/besalu_source_pages.jsonl`; estado en `evidence/anuncios_state.json`.

- Las páginas API devolvieron 460 registros únicos (10 por página), con 460/460 títulos y 460/460 fechas de publicación (2018-09-19 a 2026-12-03). La fecha de retirada/fin está explícita en 432 (2018-12-07 a 2026-12-31). Tags originales: `HISTORIC` 438, `ACTIU` 21 y `NO_VISIBLE` 1. La clasificación de procedencia incluye `Organismes municipals`; algunos avisos también incluyen `Acord`, `Recursos Humans`, `Acta`, `Interna`, `Externa` o `Recursos Econòmics`. El API no expone un procedimiento diferenciado.
- Del archivo municipal se extrajeron 217 entradas con título/texto y fecha explícita (2014-06-03 a 2020-04-15): 172 enlaces con URL/adjunto y 45 avisos presentados solo como texto, con la página municipal como fuente.
- El detalle de `178894` (`Aprov.Provisional modif. OOFF 2019`, publicado 2018-11-07) devuelve HTTP 403. El listado público sí proporciona el aviso, descripción, fecha, etiqueta y clasificación, por lo que se incluye; sus adjuntos no son legibles y el estado de captura queda `complete: false`/`truncated: true`. Se buscó una alternativa municipal/Diputació por título exacto y no se encontró un documento oficial verificable que reemplace ese detalle. No se ha excluido el aviso.

## Cobertura de planeamiento y otros límites

La página municipal de información urbanística confirma el POUM vigente, modificaciones aprobadas/en curso y enlaza documentos de esas actuaciones. La lectura en vivo del índice produjo 14 documentos de planeamiento en `evidence/proyectos.jsonl`; no se infieren fechas o coordenadas. El RPUC es la referencia oficial para versiones vigentes, pero no se combina como un feed general de anuncios. No se verificó un registro público de licencias concedidas: `licencias.enabled=false`. `schedule.enabled=false` y `geocode.jitter_missing=false`.

La cobertura del tablón comienza con los documentos disponibles desde 2014 en el archivo municipal y registros del e-tauler a partir de 2018. No se asume que el archivo web enumere publicaciones anteriores que no expone. Las publicaciones generales en BOP Girona/DOGC/BOE y los anuncios del perfil de contratación fuera de un espejo municipal dedicado quedan fuera de alcance.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_besalu` ejecuta cuatro tests deterministas: aviso no urbanístico, recorrido de dos páginas, deduplicación del archivo municipal y el parser del índice de planeamiento.
