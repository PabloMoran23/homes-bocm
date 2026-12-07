# Ribamontán al Monte

## Fuentes y cobertura

- Tablón municipal oficial: <https://ribamontanalmonte.sedelectronica.es/board/>. Consultado el 2026-12-06. Es una sede Gestiona y el lector compartido recorre el listado con su paginación AJAX «Mostrar más». No aparecen controles ni enlaces a un archivo histórico en el tablón inspeccionado; solo se capturan los avisos expuestos actualmente. No se aplican filtros de categoría, tema ni fecha.
- Inicio de la sede, con el enlace al tablón: <https://ribamontanalmonte.sedelectronica.es/info.0>. La solicitud directa de esta ruta redirigió en bucle durante la comprobación; el tablón `/board/` sí fue accesible y dio la captura completa.
- Planeamiento urbanístico: <https://aplicacionesweb.cantabria.es/gevamur/publico/expedientes/consultar>. GEVAMUR, del Gobierno de Cantabria, ofrece expedientes públicos filtrables por municipio y una API DataTables pública. Se consultó el municipio GEVAMUR 62 en las dos vistas expuestas: el listado general devolvió 8 registros CROTU y `soloCrotu=false` devolvió otros 4. Se visitaron las 12 fichas públicas `/publico/documentos/ver/{expediente}`; 10 fichas enlazan documentos descargables y 2 incluyen referencia y fecha de publicación en el BOC. Las fichas corresponden, entre otros, a actuaciones de vivienda, modificaciones de Normas Subsidiarias, el Plan Especial de La Garma y el PGOU. Se conservan los campos de fase y las fechas de fase tal como los entrega la fuente; no se interpretan como fechas de publicación. La fuente no aporta geometría.
- Archivo de Planeamiento Urbanístico (AUCAN): <https://www.territoriodecantabria.es/urbanismo/aucan> y <https://aplicacionesweb.cantabria.es/aucan/public/home>. La búsqueda oficial por Ribamontán al Monte devolvió la página municipal de AUCAN <https://aplicacionesweb.cantabria.es/aucan/public/zona/miera/ribamontanalmonte>, sin documentos asociados visibles. La base estatal de planeamiento identifica las Normas Subsidiarias de 1993, pero no es un feed de novedades: <https://cdn.mivau.gob.es/portal-web-mivau/urbanismo-suelo/planeamiento-urbanistico/Cantabria.pdf>.
- El Boletín Oficial de Cantabria es el boletín provincial general y no se captura como un segundo tablón municipal. Las referencias concretas que GEVAMUR adjunta a dos expedientes se conservan en sus fichas. El perfil de contratante es otra fuente de contratación, no un archivo municipal de avisos; no se mezcla con este tablón.

## Captura de anuncios

La captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` se hizo mediante `municipio.anuncios_runner.update` con `manifest._output_dir` apuntando a `evidence/`.

- Resultado: 14 avisos, un listado inicial y 1 clic AJAX, `truncated=false`, estado `complete=true`.
- Fechas de publicación disponibles: 14 de 14, entre 2026-03-05 y 2026-12-03. No se expusieron fechas de fin.
- Campos disponibles en las 14 filas: ID de documento, título, expediente, procedimiento, categoría original, descripción, fecha de publicación y URL oficial de vista previa. La sede no expuso enlaces de adjuntos como columnas del tablón.
- Categorías originales: Órganos de gobierno (8), Anuncios (3), Bandos (2), Empleo Público (1). Se incluyen todas; por ejemplo, el aviso «EDICTO BOC PUBLICADO CALENDARIO FISCAL 2027» (2026-12-03) y las actas de gobierno.
- Los IDs usan el host oficial y UUID de documento a través del lector Gestiona compartido.

## Planeamiento, licencias y horario

`proyectos.enabled=true` porque GEVAMUR ofrece un inventario oficial y consultable de expedientes urbanísticos municipales. El adaptador reúne sus dos vistas públicas y conserva fichas, documentos, fechas BOC y valores de fase disponibles. La cobertura se limita a ese registro: puede haber títulos numéricos, faltan geometrías y el registro no equivale a todas las publicaciones municipales. No se encontró un registro verificable de licencias concedidas, por lo que `licencias.enabled=false`. `schedule.enabled=false` porque no se verificó un calendario municipal fiable.

## Verificación

Ejecutado con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:

```text
python -m unittest municipio.test_ribamontan_al_monte
Ran 2 tests ... OK
```

Los tests prueban la conservación de un aviso no urbanístico y la lectura de más de una página, además de que el adaptador delega al lector compartido.
