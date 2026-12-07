# El Rubio — captura municipal (INE 41084)

Investigación y captura ejecutadas el 5 de diciembre de 2026.

## Tablón municipal de anuncios

Fuente oficial: [Tablón de anuncios de la sede electrónica](https://elrubio.sedelectronica.es/board/). La sede Gestiona identifica el tablón desde el enlace «Tablón de anuncios» de [Inicio](https://elrubio.sedelectronica.es/info.0). Se consultó el tablón completo visible, sin filtrar por materia, categoría ni fecha. La lectura real produjo 2 anuncios, hizo 0 peticiones «Mostrar más» y devolvió `truncated=false` (`complete=true`). El resultado se guardó mediante `municipio.anuncios_runner.update` en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

Avisos publicados actualmente en el listado:

- **701-25026 ACTA SEGUNDA TRIBUNAL MONITOR DEPORTIVO** — publicación 2026-11-30; expediente 701/2026; categoría original «Empleo Público»; procedimiento «Contrataciones». [Documento en la sede](https://elrubio.sedelectronica.es/preview-document/08643ef6-0d78-4192-aba9-ff21092f2d42).
- **758-2026 Anuncio BOP aprobación inicial presupuesto 2026** — publicación 2026-11-09; expediente 758/2026; categoría original «Presupuesto»; procedimiento «Elaboración y Aprobación del Presupuesto». [Documento en la sede](https://elrubio.sedelectronica.es/preview-document/375dd526-c20a-4c74-aa72-ef47d2e4f5c2).

El portal de inicio enlaza una opción llamada «Archivo», pero al abrirla redirige a la pantalla «Identificación electrónica» e indica que es necesario identificarse. Por tanto no se ofrece un archivo público consultable en esa ruta; no se incorporaron entradas privadas ni se accedió con credenciales. No se encontró una réplica municipal adicional del tablón. La página municipal de noticias puede anunciar convocatorias, pero no es un segundo tablón oficial de avisos y enlaza a la sede para su publicación. El BOP general de Sevilla y Licyt@l son fuentes separadas, no capturadas como tablón municipal.

Los datos capturados conservan IDs estables Gestiona basados en la sede y UUID documental, URL pública del documento, título, expediente, descripción, procedimiento, categoría y fecha explícita. No se documentó fecha de fin ni adjuntos adicionales en las filas consultadas. Ambos avisos quedan `clase: pendiente` para clasificación posterior.

## Planeamiento

Se mantiene la salida habitual de proyectos porque el Ayuntamiento publica el [inventario PGOU 2016](https://www.elrubio.es/es/ayuntamiento/pgou-2016-00001/) y ofrece 12 enlaces oficiales de documentos PDF bajo `https://www.elrubio.es/export/sites/elrubio/.galleries/documentos-PGOU/`. El adaptador registra cada documento con URL de origen y sin inventar fechas de aprobación, coordenadas ni fases. Este inventario acredita documentación oficial de planeamiento; no se afirma que cada documento sea una actuación en ejecución ni que represente todo el planeamiento municipal vigente. El feed fue consultado con respuesta HTTP 200 y los 12 enlaces se extrajeron. No se detectó paginación en la página del inventario.

Ejemplo de documento: [Normas urbanísticas (PDF)](https://www.elrubio.es/export/sites/elrubio/.galleries/documentos-PGOU/400_04-APROB-INI_NORMAS_URBANISTICAS_2016_02_24.pdf).

## Ejecución y cobertura

- Manifest: anuncios habilitados con lector Gestiona compartido y URL oficial `https://elrubio.sedelectronica.es/board/`; proyectos habilitados; licencias y agenda deshabilitadas; `geocode.jitter_missing=false`.
- Captura: `update` devolvió `status=ok`, 2 filas, 0 clics y sin truncamiento. Evidencia local: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json`.
- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_el_rubio` — 3 tests correctos, incluidos un aviso no urbanístico y paginación simulada.
- Cobertura parcial conocida: el «Archivo» de la sede requiere identificación y no se presenta como archivo público. El lector compartido captura todos los registros que el tablón público expone en su lectura actual.
