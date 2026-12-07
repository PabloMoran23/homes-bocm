# Sabiote: fuentes y captura

## Anuncios oficiales

La captura une dos fuentes municipales oficiales:

1. **Tablón electrónico Gestiona:** <https://sabiote.sedelectronica.es/board/>. La lectura pública realizada el 7 de diciembre de 2026 devolvió el estado explícito «No se han encontrado elementos». Se configura el lector compartido `municipio.gestiona_board.read_board`; el tablón vacío se considera completo porque la sede lo confirma expresamente.
2. **Archivo de Tablón de anuncios del Ayuntamiento:** <https://sabiote.com/categoria/tablon-de-anuncios/>. Es un archivo municipal específico, no una sección temática de urbanismo. Se recorrieron la página inicial y las páginas 2 a 13 (13 páginas en total; la última contiene el último registro). La categoría de WordPress informó 121 publicaciones. Se cotejaron las URL listadas con las publicaciones públicas de la API WordPress de esa categoría y se incorporaron sus fechas, contenido, categorías y enlaces a documentos cuando estaban presentes. La captura deduplicó por URL de publicación.

La página de transparencia municipal también enlaza el tablón y muestra una selección de documentos recientes: <https://sabiote.com/portal-de-transparencia/>. Se usa el archivo paginado de tablón como listado completo, no esa selección de portada.

El adaptador se encuentra en `municipio/adapters/sabiote.py`. Para el Gestor usa el lector común y para el archivo web implementa `BoardResult`; la unión conserva todas las categorías sin filtrar por asunto ni fecha. Los identificadores del archivo se derivan de la URL canónica del post y son estables. Las categorías de WordPress se conservan como `categoria`; no se hallaron campos publicados de expediente o procedimiento en las entradas web.

## Captura local

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` en `evidence/`, el 7 de diciembre de 2026:

- Resultado: `status=ok`, `complete=true`, `truncated=false`.
- Gestiona: tablón verificado vacío; 0 anuncios y 0 páginas adicionales.
- Archivo municipal: 13 páginas visitadas (portada y páginas 2–13), 121 registros.
- Unión deduplicada: 121 anuncios; 121 URL e IDs únicos. El estado del runner informa `clicks=13`, que en el lector municipal representa las páginas de archivo recorridas.
- Fecha de publicación explícita recuperada para 121/121 registros; rango 2016-06-21 a 2026-10-29.
- Categoría original disponible en 121/121; descripción/contenido disponible en 109/121; al menos un adjunto en 100/121.
- Los archivos de captura son `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.

No se identifica un fallo parcial en las fuentes accesibles. El servicio general del [Boletín Oficial de la Provincia de Jaén](https://bop.dipujaen.es/) y la contratación pública independiente son fuentes distintas; no se incorporan como tablones municipales ni se consideran una carencia de esta cobertura.

## Planeamiento, licencias y otros feeds

La referencia municipal en el [Portal de Transparencia](https://sabiote.com/portal-de-transparencia/) identifica como instrumento vigente las Normas Subsidiarias aprobadas en 1985 y remite a la consulta documental de la Junta de Andalucía (<https://ws132.juntadeandalucia.es/situadifusion/pages/search.jsf>). Esa consulta requiere seleccionar municipio/provincia y acceder a documentos; no constituye un inventario municipal fiable y consultable de expedientes o proyectos actuales. Por ello `proyectos.enabled=false`. No se verificó un registro público y fiable de licencias concedidas (`licencias.enabled=false`). No se configuró agenda municipal (`schedule.enabled=false`).

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sabiote` pasa 3 pruebas: aviso de empleo (no urbanismo), metadatos/adjuntos y paginación entre páginas. La lectura en vivo produjo anuncios y quedó completa.
