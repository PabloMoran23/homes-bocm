# Matallana de Torío — fuentes municipales

## Tablón oficial (captura principal)

- Tablón Gestiona de la sede electrónica: https://aytomatallanadetorio.sedelectronica.es/board/
- Enlace del Ayuntamiento bajo «Tablón de Anuncios»: https://www.aytomatallanadetorio.es/ayuntamiento/tablon-de-anuncios/ . En la consulta pública redirigió al tablón anterior; es el mismo listado, no una fuente adicional.
- La portada oficial de la sede identifica el tablón y muestra avisos publicados: https://aytomatallanadetorio.sedelectronica.es/info.0
- Lectura de prueba en vivo el 2026-12-06 mediante `municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en `evidence/`: 15 registros, una pulsación de «Mostrar más», `truncated=false` y `anuncios_state.complete=true`. Los ficheros `evidence/anuncios.jsonl` y `evidence/anuncios_state.json` conservan la captura.
- Páginas consultadas por el lector: página inicial `/board/` y una continuación AJAX de Wicket con sesión/cookie, enlazada por el botón «Mostrar más» (URL dinámica `../?x=…`). El lector deduplicó por los UUID de documento de Gestiona.
- La captura incluyó todos los registros que expuso el tablón en esas páginas, sin filtro temático. Los 15 avisos muestran fecha de publicación explícita, título, categoría original, procedimiento original, expediente y URL absoluta al documento de la sede. Categorías: Bandos (8), Anuncios (4), Ayudas y Subvenciones (1), Empleo Público (1), Órganos colegiados (1). Procedimientos: Procedimiento Genérico (11), Subvenciones Solicitadas a Otra Administración (3), Otros (1). Fechas de publicación observadas: 2025-02-11 a 2026-12-01. No se halló fecha final de exposición ni adjunto individual en las filas del tablón; se conserva el enlace de vista previa del documento.
- Hay avisos ajenos a urbanismo, incluidos bandos, un edicto de cobranza y una convocatoria de pleno. Se mantienen junto con el resto de categorías.
- No se encontró un enlace a archivo histórico separado ni filtros que expongan anuncios ya retirados. La integridad declarada cubre las páginas actualmente expuestas por el tablón. No se encontró una réplica oficial distinta; la página municipal enlaza a este mismo tablón.

## Fuentes municipales útiles fuera de la captura

- Boletín Oficial de la Provincia de León: https://bop.dipuleon.es/ . Es un boletín provincial general, sin un archivo de edictos exclusivo de Matallana de Torío verificado aquí, por lo que queda fuera de esta captura municipal.
- Perfil del contratante municipal en la sede: https://aytomatallanadetorio.sedelectronica.es/contractor-profile-list . Se enlaza desde la sede como servicio independiente; no es el tablón municipal y no se incorpora como anuncios.

## Planeamiento y proyectos

- La Diputación de León publica el estado provincial del planeamiento, documentos de las Normas Urbanísticas Territoriales de León e información pública por municipios: https://www.dipuleon.es/municipios/planeamiento-urbanistico-y-ordenacion-del-territorio/ . La Junta ofrece un servicio oficial de consulta de documentos de planeamiento: http://servicios.jcyl.es/PlanPublica/ .
- El CSV oficial de la Junta (https://www.jcyl.es/jcyl/cit/planeamiento_SiuCyL.csv) identifica Matallana de Torío (24098) como NUT, año de aprobación 2024, y ofrece un visor SIUCyL específico (https://idecyl.jcyl.es/siur/index.html?id=24098) y una búsqueda pública de documentos de planeamiento (http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=098). La consulta específica de documentos no respondió de forma estable desde este entorno.
- `proyectos.enabled=true` para conservar el registro del instrumento vigente que ofrece SIUCyL. El adaptador publica una sola ficha de NUT aplicable, con el año (no una fecha inventada), enlaces oficiales al visor y a la búsqueda documental, y sin geometría. La Junta no ofrece en estas fuentes una relación verificable de proyectos o expedientes municipales activos; la ficha se identifica explícitamente como estado de planeamiento y no como un proyecto activo. La captura de anuncios recoge, sin filtro, cualquier expediente de planeamiento que se publique en el tablón.
- Captura local complementaria mediante `backfill_proyectos` el 2026-12-06: 1 fila en `evidence/proyectos.jsonl`; el feed fuente devuelve el registro INE 24098. La búsqueda documental enlazada no pudo verificarse de forma estable desde este entorno.
- `licencias.enabled=false`: la web municipal describe cómo solicitar licencias, pero no se verificó un registro público de licencias concedidas.
