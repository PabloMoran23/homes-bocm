# Carballeda de Avia: fuentes y captura

Revisión y captura pública: 2026-12-06. Identidad: INE `32018`, Ourense,
Galicia.

## Anuncios

La captura une dos canales oficiales, sin filtros por tema, categoría o fecha:

1. [Taboleiro de anuncios de la sede electrónica](https://carballedadeavia.sedelectronica.es/board/), publicado por la sede Gestiona. Se leyó con `municipio.gestiona_board.read_board`; el tablón confirmó un listado completo de una página, con 3 avisos. Los tres incluyen título, enlace de vista previa, categoría `Anuncios`, procedimiento, expediente, descripción y fecha de publicación. Fechas observadas: 2026-11-13 a 2026-12-03. No hay fechas de fin indicadas.
2. Archivo [Anuncios del sitio municipal](https://carballedadeavia.com/category/anuncios/), un archivo público y paginado enlazado desde la web oficial. Se recorrió su API pública de WordPress (`https://carballedadeavia.com/wp-json/wp/v2/categories?slug=anuncios` y `/wp-json/wp/v2/posts`, categoría 142): 190 entradas en 2 páginas (100 + 90). La fecha de publicación y el título constan en cada entrada; 187 tienen descripción y 131 incluyen enlaces adjuntos, 241 enlaces en total. Fechas: 2022-11-18 a 2026-11-20.

La unión produjo 193 registros (190 del archivo y 3 del tablón), todos con fecha documentada; las IDs tienen prefijos estables por fuente y los avisos Gestiona conservan expediente, procedimiento y descripción. Los registros nuevos quedan `pendiente` de clasificación. Captura en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`, vía `municipio.anuncios_runner.update` con `_output_dir` apuntando a `evidence/`: `complete: true`, `rows: 193`, sin páginas fallidas ni truncamiento.

El sitio municipal enlaza además un Perfil do Contratante externo. Se deja como enlace útil, fuera del conjunto porque es un servicio de contratación separado. No se encontró una edición o archivo de boletín municipal distinto; el BOP de Ourense es provincial general y no se incorpora como tablón municipal. La etiqueta del archivo web es amplia (incluye noticias, avisos y convocatorias), así que se capturó entero para no excluir publicaciones municipales.

## Planeamiento y proyectos

El registro oficial [XeoCatálogo/SIOTUGA de la Xunta](https://xeocatalogo.xunta.gal/xeocatalogo/srv/api/records/GLG_SIOTUGA_PXOM_carballeda_de_avia_20030321) identifica el PXOM aprobado el 2003-03-21 y su documentación (información, ordenación, memoria, normativa y catálogo). La [ficha de la Axencia de Protección da Legalidade Urbanística](https://axenciaurbanistica.xunta.gal/gl/carballeda-de-avia) también enlaza el plan. El registro permite mantener una salida de planeamiento separada de anuncios; no acredita expedientes de planeamiento en curso ni geometría lista para publicación. El adaptador publica el registro del PXOM con su fecha explícita y sin inferir actividad, geometría ni fechas nuevas.

No se verificó un registro público fiable de licencias concedidas (`licencias.enabled: false`). No hay agenda pública de ejecución verificada (`schedule.enabled: false`); la geocodificación no añade jitter a ubicaciones ausentes.

## Validación

- `python -m unittest municipio.test_carballeda_de_avia`: 3 pruebas correctas, incluido un aviso no urbanístico y paginación simulada del lector compartido.
- Captura en vivo de `municipio.anuncios_runner.update`: `status: ok`, 193 avisos, archivo web recorrido en 2 páginas, tablón Gestiona completo, `truncated: false`.
