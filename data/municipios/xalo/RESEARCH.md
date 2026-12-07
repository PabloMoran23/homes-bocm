# Xaló: fuentes y cobertura

## Anuncios oficiales

- Tablón municipal oficial (Gestiona): https://xalo.sedelectronica.es/board/
- Entrada a la sede: https://xalo.sedelectronica.es/
- Se usó `municipio.gestiona_board.read_board` a través de `municipio.anuncios_runner.update`, sin filtros de categoría, asunto ni fecha. La página del tablón expone búsqueda textual, pero no ofrece un archivo histórico ni un selector de páginas; el lector sigue el mecanismo Wicket «Mostrar más» cuando está presente.
- En la captura en vivo del 2026-12-05 23:32 UTC se visitó una página del tablón, se hicieron 0 clics de paginación y se obtuvo 1 aviso. El estado devolvió `complete: true`, `truncated: false`. El aviso publicado el 2026-11-23 conserva título, expediente `1090/2026`, procedimiento `Certificats o Informes`, categoría original `Edictes`, descripción y enlace al documento. No se hallaron más listados oficiales de avisos ni una opción de archivo en la sede.
- Evidencia local de la captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`; HTML de la página fuente: `evidence/xalo-board-source.html`.

## Otras fuentes oficiales revisadas

- La web municipal está alojada por la Diputación de Alicante y mantiene páginas de Urbanismo: https://www.xalo.org/es/el-ayuntamiento/regidories/urbanisme/ y https://www.xalo.org/es/urbanisme/. La página específica «Información pública» es https://www.xalo.org/es/el-ayuntamiento/regidories/urbanisme/urbanisme/planejament-en-tramit/informacio-publica/ y muestra una única publicación, la Modificación puntual n.º 9, sin fecha reciente ni un índice actualizado.
- La transparencia de la sede enlazada desde el anuncio oficial del DOGV expone la carpeta específica de la Modificación puntual n.º 15A: https://xalo.sedelectronica.es/transparency/aeed1fac-ec51-4223-ba25-7e8ee4026081/. Contiene tres documentos públicos (EATE, versión inicial del plan y publicación de exposición en DOGV). Confirma un expediente urbanístico, pero es una carpeta de un único expediente, no un registro general de proyectos ni de avisos. El anuncio del DOGV de 2025-06-17 describe la modificación y la información pública: https://dogv.gva.es/datos/2025/06/17/pdf/2025_18084_es.pdf.
- Por ello `proyectos.enabled` permanece en `false`: las páginas de planeamiento no forman un feed municipal completo y actualizado; sus fichas sirven como evidencia puntual y no permiten afirmar cobertura de todos los proyectos. Licencias y calendario también quedan desactivados según alcance. La carpeta de la Modificación 15A se conserva como enlace útil, no como una fuente de anuncios paralela al tablón.
- El DOGV y el BOP de Alicante son gacetas generales, no archivos dedicados exclusivamente a Xaló; quedan fuera del capture municipal. El anuncio DOGV citado arriba se enlaza como evidencia de la ficha 15A. No se identificó un tablón municipal adicional alojado por la Diputación, ni otro portal de contratación municipal dedicado.

## Prueba

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_xalo` pasa. La prueba simula dos páginas del lector Gestiona e incluye una convocatoria de empleo para verificar que un aviso ajeno al urbanismo se conserva, además de la fecha y categoría originales.
