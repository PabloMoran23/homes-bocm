# La Pola de Gordón: fuentes oficiales

## Tablón municipal

- Tablón de anuncios Gestiona: https://aytolapoladegordon.sedelectronica.es/board/
- Página de inicio de la sede, que muestra el módulo “Tablón de anuncios”: https://aytolapoladegordon.sedelectronica.es/info.0
- Web municipal, entrada a urbanismo: https://ayto-lapoladegordon.es/ayuntamiento/urbanismo

El tablón oficial usa Gestiona. Se configuró `anuncios.enabled: true` con la URL oficial del tablón y el lector compartido, sin filtros. La captura en `evidence/anuncios.jsonl` devolvió 10 avisos y `evidence/anuncios_state.json` indica `complete: true`, un clic “Mostrar más” (dos páginas/solicitudes de listado en total) y cero truncamiento. Los diez registros tenían título, URL de documento, expediente, procedimiento, categoría, descripción y fecha explícita de publicación; ninguno mostró fecha final. Las fechas presentes abarcan 2020-02-03 a 2026-12-02. El conjunto incluye empleo público, ordenanza, consulta pública y avisos generales.

El tablón es la lista pública de exposición vigente, no un archivo histórico completo; la propia sede no ofrece un archivo adicional en la página revisada. La captura se considera completa respecto a esa lista pública porque el paginador terminó normalmente. No se incluyó el BOP provincial general ni el perfil de contratación separado: son feeds distintos, no el tablón municipal.

## Planeamiento

La web municipal enlaza el archivo oficial de Planeamiento Urbanístico y Ordenación del Territorio de Castilla y León, filtrado para provincia 24 y municipio 114. Consulté tanto el inventario de documentos vigentes como la página separada de documentos en información pública:

- Archivo vigente (PLAU): https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=114
- Información pública (PLAI): https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=114
- Mapa oficial municipal: https://idecyl.jcyl.es/siur/index.html?id=24114

Ambas listas verificaron el código INE 24114. La captura del 2026-12-06 encontró tres documentos en el inventario vigente y uno en información pública (4 IDs únicos). Los registros exponen libro/instrumento, título, fecha de publicación y fecha de acuerdo; fechas conservadas en ISO 8601. El feed confirma planeamiento, pero no ofrece geometría en las filas examinadas, así que los proyectos quedan con `publication_ready: false` y geometría no disponible. El archivo público se conserva como cobertura de información pública; estas listas no son un inventario de licencias.

## Reproducibilidad y límites

- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_la_pola_de_gordon` (2 pruebas, OK).
- Captura en vivo: `municipio.anuncios_runner.update` con `manifest._output_dir` dirigido a `evidence/`; 10 avisos, un clic de paginación, estado completo.
- Planeamiento leído con `LaPolaDeGordonAdapter.backfill_proyectos` y guardado junto a la evidencia en `evidence/proyectos.jsonl` (4 filas).
- No se identificó un registro público municipal verificable de licencias; licencias y agenda se mantienen desactivadas. No se infirieron fechas ni coordenadas.
