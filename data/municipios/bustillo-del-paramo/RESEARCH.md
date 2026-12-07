# Bustillo del Páramo — INE 24026

Verificación y captura local: 2026-12-06. Comunidad autónoma: Castilla y León.

## Anuncios oficiales

- Tablón municipal oficial: https://aytobustillodelparamo.sedelectronica.es/board/
- La página municipal enlazada como “Tablón de Anuncios” redirige al mismo tablón: https://www.aytobustillodelparamo.es/ayuntamiento/tablon-de-anuncios/index.html
- Inicio e identificación municipal de la sede: https://aytobustillodelparamo.sedelectronica.es/info.0
- El tablón es Gestiona; se configura el lector compartido, sin filtros por asunto, categoría o fecha. El primer listado respondió con 2 filas, sin control “Mostrar más”/paginación. Se devolvieron ambas y el lector informó `clicks=0`, `truncated=false` (lectura completa del listado expuesto).
- Anuncios capturados: 2. Fechas de publicación expresas: 2026-11-25 y 2026-06-02. Hay título, expediente, categoría original, procedimiento, descripción, URL de documento y fechas en los dos registros; no aparece fecha final. Las categorías/procedimientos originales son “Ayudas y Subvenciones” / “Subvenciones Solicitadas a Otra Administración” y “Empleo Público” / “Concesión de Subvenciones”. La clasificación queda `pendiente` para el pipeline común.
- El sitio público no presentó archivo/histórico del tablón separado ni controles para consultarlo. La página del tablón y la portada de la sede muestran el listado público actual. Por tanto, la captura acredita el listado expuesto en la fecha de ejecución, no anuncios ya retirados.
- Enlace útil independiente: perfil del contratante municipal, con vínculo a su perfil actual de sede y a la Plataforma de Contratación del Sector Público: https://www.aytobustillodelparamo.es/perfil-del-contratante/ . Es un feed de contratación separado, no se suma al tablón; el BOP de León general tampoco se trata como tablón municipal.

## Planeamiento y proyectos

- Fuente municipal: https://www.aytobustillodelparamo.es/ayuntamiento/normativa-municipal/urbanismo/ — HTTP 200. La página acredita las Normas Urbanísticas Municipales definitivas, ratificadas en pleno el 2012-06-21 y publicadas el 2012-12-12. Enlaza la normativa, catálogo, memoria vinculante y planos municipales.
- Documento normativo municipal: https://www.aytobustillodelparamo.es/export/sites/aytobustillodelparamo/galerias/descargas/Normas_Urbanisticas/DN-NU_Normativa_Bustillo_definitiva_2012.pdf
- Archivo público autonómico vinculado por el ayuntamiento: http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&provincia=24&municipio=026 . La página municipal también enlaza la vista de planeamiento en información pública: http://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&provincia=24&municipio=026 .
- El adaptador emite un único registro para las Normas Urbanísticas Municipales vigentes, con fecha de aprobación y publicación expresas y enlaces a los documentos oficiales disponibles. No se convierte cada PDF de plano en un proyecto independiente. Sin geometría de expediente verificada: `publication_ready=false`, `geometry_status=unavailable`; calendario apagado, licencias apagadas y `geocode.jitter_missing=false`.

## Ejecución y cobertura

- `municipio.anuncios_runner.update` ejecutado con `manifest._output_dir` apuntando a `evidence/`: 2 anuncios, lectura completa del listado, sin fallos.
- Salidas locales: `evidence/anuncios.jsonl`, `evidence/anuncios_state.json` y `evidence/proyectos.jsonl`.
- Pruebas: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_bustillo_del_paramo -v` — 3 pruebas correctas. Incluye la unión de filas de varias páginas simuladas del lector Gestiona y un aviso no urbanístico.
- El ayuntamiento publica actas, ordenanzas y normativa en páginas propias; no son archivos de anuncios adicionales. No se halló un archivo público municipal del tablón. La captura de anuncios comprende el tablero actual expuesto, mientras que proyectos se limita al instrumento de planeamiento verificado.
