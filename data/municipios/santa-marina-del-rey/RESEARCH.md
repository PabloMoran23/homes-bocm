# Santa Marina del Rey: captura de anuncios y planeamiento

## Fuentes oficiales comprobadas

- [Tablón municipal “Bandos y Anuncios”](https://www.aytosantamarinadelrey.es/ayuntamiento/tablon-de-anuncios/): página índice del Ayuntamiento. Enlaza el archivo municipal y el tablón vigente de la sede electrónica.
- [Archivo municipal de bandos y anuncios](https://www.aytosantamarinadelrey.es/ayuntamiento/tablon-de-anuncios/indexOld.html): archivo público paginado. Se recorrieron la primera página y `?page=2`; la segunda es la última (no ofrece enlace “Siguiente”).
- [Tablón de la sede Gestiona](https://aytosantamarinadelrey.sedelectronica.es/board): se leyó mediante `municipio.gestiona_board.read_board`, conservando campos originales y el enlace oficial `preview-document`.
- [Normativa urbanística municipal](https://www.aytosantamarinadelrey.es/ayuntamiento/normativa-municipal/urbanismo/): confirma las Normas Urbanísticas Municipales y enlaza el archivo autonómico oficial.
- [Inventario del Archivo de Planeamiento Urbanístico de Castilla y León](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&municipio=159&provincia=24&bIncluirHist=S): feed dedicado al municipio, con la opción oficial de incluir documentos históricos. La página indicaba “Actualizado a: 04-dic-2026”.
- [Planeamiento en información pública](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&municipio=159&provincia=24): enlace oficial consultado como alternativa de planeamiento en trámite; no se incorporó al inventario porque la fuente de documentos aprobados ofrece el feed completo del municipio.

El portal municipal confirma que el anuncio publicado en tablón/sede tiene carácter oficial. El espejo antiguo está alojado en la infraestructura de la Diputación de León, pero es una sección dedicada del tablón del Ayuntamiento. No se consultó el BOP de León general ni se capturaron como fuentes independientes el perfil de contratante o la plataforma de contratación; son feeds provinciales/servicios distintos. Si una publicación del tablón enlaza a uno de ellos, el enlace queda preservado en el registro cuando está disponible.

## Captura de anuncios en vivo

Captura realizada el **2026-12-06** con `municipio.anuncios_runner.update` y `manifest._output_dir = evidence/`.

- Índice municipal: 1 página revisada; enlaza ambas fuentes del tablón.
- Gestiona: 1 página revisada, **1 anuncio**, 0 clics de paginación, respuesta completa. La fila trae título, fecha de publicación `2026-11-06`, expediente `78/2026`, procedimiento `Subvenciones Solicitadas a Otra Administración`, categoría `Ayudas y Subvenciones`, descripción y enlace de documento.
- Archivo municipal: **2 páginas de índice** (10 registros en la primera, 9 en la segunda) y **19 páginas de detalle** revisadas. Fechas explícitas de publicación entre `2012-10-01` y `2021-01-08`; cada registro conserva la URL de detalle y la URL de la página de archivo. Se conservaron descripciones y adjuntos cuando la página los ofrece. Un ejemplo no urbanístico capturado es “[Bando perros](https://www.aytosantamarinadelrey.es/_contenidos/tablon-de-anuncios/2020/Bando_perros.html)” (`2020-08-14`); también aparece una plaza temporal de administrativo (`2017-05-03`).
- Resultado combinado: **20 anuncios**, 20 con `clase: pendiente`, `truncated: false`, `complete: true`; los IDs del archivo se basan en sus URL oficiales y Gestiona conserva el ID estable del lector compartido. El archivo municipal no publica categoría/procedimiento estructurados en sus fichas históricas; esos campos no se inventan. El registro Gestiona sí conserva la categoría y procedimiento originales.
- La última página histórica expuesta termina en `2012-10-01`; el sitio no ofreció una página anterior. La captura cubre todas las páginas accesibles que ofrece el archivo, sin afirmar que contenga publicaciones anteriores no expuestas.

El estado y los registros de esta lectura quedaron en `evidence/anuncios_state.json` y `evidence/anuncios.jsonl`. Se preservan allí las URL oficiales de cada aviso, las páginas de archivo, y las URL de adjuntos/enlaces documentales cuando están expuestas.

## Planeamiento separado de anuncios

Se activó `proyectos` porque el archivo autonómico oficial expone un inventario municipal estable con IDs de documento, enlaces a índice/documentos y fechas expresas. La lectura incluyó el checkbox “Mostrar históricos” (`bIncluirHist=S`) y devolvió **7 documentos**: publicados entre `2001-05-29` y `2020-11-23`, con fecha de acuerdo también disponible en las siete filas. El feed contiene Normas Urbanísticas Municipales, el Plan Especial de Protección del Camino de Santiago, las Normas Subsidiarias y sus modificaciones/correcciones. El fichero de trabajo quedó en `evidence/proyectos.jsonl`; no contiene geometrías verificadas.

No se verificó un registro público de licencias concedidas; por eso `licencias.enabled: false`. `schedule.enabled` queda desactivado y `geocode.jitter_missing` en `false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_santa_marina_del_rey` — 3 pruebas, todas correctas. Cubren un aviso no urbanístico, paginación/unión de fuentes y el inventario de planeamiento.
