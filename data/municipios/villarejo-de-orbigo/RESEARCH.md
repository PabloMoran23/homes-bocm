# Villarejo de Órbigo — INE 24223

Verificación en vivo y captura: 6 de diciembre de 2026.

## Tablones y cobertura de anuncios

- [Índice municipal «Bandos y Anuncios»](https://www.aytovillarejodeorbigo.es/ayuntamiento/tablon-de-anuncios/) — HTTP 200. Publica enlaces distintos al tablón web municipal y al tablón de la sede electrónica.
- [Tablón web municipal antiguo](https://www.aytovillarejodeorbigo.es/ayuntamiento/tablon-de-anuncios/indexOld.html) — HTTP 200, pero solo entrega una carcasa vacía con «Fecha de publicación» 1970 y controles Anterior/Siguiente; no contiene filas, anuncios ni enlaces a documentos. No confirma un tablón vacío ni un archivo consultable. No se halló otro archivo histórico municipal de anuncios. Esta fuente antigua no aporta registros verificables; la cobertura temporal del capturador queda limitada a lo que expone el tablón vigente.
- [Tablón oficial de la Sede Electrónica](https://aytovillarejodeorbigo.sedelectronica.es/board/) — HTTP 200, plataforma Gestiona. Se utilizó el lector compartido `municipio.gestiona_board.read_board`: una página inicial y una llamada Wicket «Mostrar más»; 15 anuncios únicos, `clicks: 1`, `truncated: false`, `complete: true` para ese tablón. Se recorrió la paginación expuesta hasta su final. No hubo filtro por título, fecha, materia o categoría.
- [Inicio de la sede](https://aytovillarejodeorbigo.sedelectronica.es/info.0) enlaza los anuncios vigentes. El enlace «Archivo» revisado conduce al catálogo de trámites (`/dossier.1`, consulta de fondos del archivo), no a un archivo histórico de anuncios.

La captura produjo 15 avisos, publicados entre 2025-02-10 y 2026-12-04. Los 15 exponen fecha de publicación, expediente, procedimiento, categoría y descripción; no se observó fecha de fin. Los títulos incluyen avisos generales y bandos, cacerías, empleo público, ordenanza, cobranza, planeamiento, festivos y subvención. Se conservan las categorías y procedimientos originales. Cada aviso conserva su URL pública `preview-document` como enlace al documento fuente. El JSONL y el estado de captura están en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

La unión municipal se marca `truncated: true` (`complete: false`) porque el enlace oficial al tablón web antiguo todavía responde con un shell paginado sin filas y sin confirmación de estado vacío. El adaptador conserva los 15 registros verificables de Gestiona; la falta de contenido en el espejo no se trata como prueba de que no publicó otros avisos.

La cobertura representa los registros que el tablón vigente publica ahora, no el histórico completo de publicaciones retiradas. La página web municipal antigua parece inactiva y no permite comprobar si contuvo avisos anteriores. El BOP general de León, el BOCYL general y el perfil de contratante son fuentes distintas; no se agregaron como tablones municipales. Por ejemplo, la [edición general del BOP de León](https://bop.dipuleon.es/) no es una réplica dedicada del tablón.

## Planeamiento (salida separada)

El Ayuntamiento enlaza desde su página de [Normativa Urbanística](https://www.aytovillarejodeorbigo.es/ayuntamiento/normativa-municipal/urbanismo/) dos consultas municipales del Archivo de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León, filtradas por provincia 24 y municipio 223:

- [Planeamiento en información pública](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&provincia=24&municipio=223) — HTTP 200; tabla consultada sin registros para Villarejo de Órbigo en esta captura.
- [Archivo de planeamiento vigente e histórico](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=223) — HTTP 200; indica actualización 2026-12-04 y ofrece el inventario municipal con fechas de publicación y acuerdo. El parser recibió 7 registros y 9 enlaces documentales. No se limitó a urbanismo vigente reciente: conserva las siete filas que devuelve la consulta municipal, incluidas las Normas Subsidiarias y modificaciones anteriores.

Los siete registros observados, con fechas expresamente publicadas, son:

| Fecha de publicación | Fecha de acuerdo | Instrumento | Título |
| --- | --- | --- | --- |
| 1998-04-30 | 1997-12-22 | NS | MODIFICACION PUNTUAL: CATEGORIAS DEL SNU |
| 1996-03-01 | 1996-02-01 | NS | NORMAS SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL |
| 2007-12-07 | 2007-09-20 | NS | MODIFICACIÓN PUNTUAL Nº 1 PARA CAMBIO DE UBICACIÓN DE SUELO DE EQUIPAMIENTO CULTURAL EN VEGUELLINA DE ÓRBIGO |
| 2014-05-30 | 2013-11-28 | NS | MODIFICACIÓN PUNTUAL Nº 4 DE LAS NN.SS. INCLUSION COMPLETA EN SUELO URBANO DE UNA PARCELA (RECLASIFICACIÓN DE SUELO NO URBANIZABLE A URBANO) |
| 2025-11-07 | 2025-09-11 | ED | ESTUDIO DE DETALLE PARA LA MODIFICACIÓN DE ALINEACIONES Y REFORMA DE TRAZADO DE VIALES EN EL POLÍGONO AGROINDUSTRIAL DEL ÓRBIGO. |
| 2026-08-05 | 2026-07-01 | ED | ESTUDIO DETALLE, REFERIDO A LA AGRUPACIÓN DE PARCELAS EN EL POLÍGONO AGROINDUSTRIAL. |
| 2026-11-09 | 2026-07-30 | NS | MODIFICACIÓN Nº 5 DE LAS NS PARA ADAPTAR EL RÉGIMEN DE LAS DISTINTAS CATEGORÍAS DE SUELO RÚSTICO A LA NORMATIVA VIGENTE. |

La captura de planeamiento está separada en `evidence/proyectos.jsonl`. No se inventan coordenadas ni geometrías: `publication_ready` es falso y el estado geométrico es `unavailable`.

## Límites y configuración

La consulta del archivo de la Junta es un inventario municipal de planeamiento, no un registro de licencias concedidas; por eso `licencias.enabled: false`. Se conserva `proyectos.enabled: true` porque sí existe un inventario oficial municipalizado y verificable. `schedule.enabled: false` y `geocode.jitter_missing: false`.

Pruebas deterministas ejecutadas con el intérprete solicitado:

```text
/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_villarejo_de_orbigo -v
Ran 2 tests — OK
```

La prueba del tablón incluye un aviso no urbanístico y verifica una segunda página Wicket; la otra comprueba las fechas y el enlace del parser de planeamiento. La lectura real con `municipio.anuncios_runner.update` escribió 15 anuncios y estado completo en el directorio local `evidence/`.
