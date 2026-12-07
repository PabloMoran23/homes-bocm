# Madroñera — INE 10113

## Fuentes oficiales y alcance

- Tablón municipal Gestiona: <https://madronera.sedelectronica.es/board/>.
  Es el tablón enlazado desde la sede electrónica del Ayuntamiento. Responde
  públicamente con HTTP 200 y ofrece documentos `preview-document` por aviso.
  El manifest activa el lector compartido, sin filtros por tema, categoría o
  fecha.
- Inicio de la sede: <https://madronera.sedelectronica.es/info.0>. La navegación
  enlaza directamente el Tablón de anuncios. No se encontró un enlace a archivo
  histórico del tablón en el listado público. La entrada de navegación
  «Archivo» pertenece a las secciones de transparencia y no se identificó como
  archivo del tablón.
- Canal municipal de información: <https://www.bandomovil.com/madronera>.
  Es una página de avisos y noticias breves, no un tablón oficial ni una gaceta
  municipal paralela verificable; sus publicaciones enlazan a la sede para los
  anuncios formales. Se conserva como enlace útil, sin mezclar noticias/eventos
  con el inventario del tablón.
- El BOP de Cáceres es un boletín provincial general, no un archivo dedicado a
  Madroñera. La sede ya publica los avisos municipales, incluidos los que citan
  documentos BOP. No se incorpora el BOP completo ni una plataforma de
  contratación independiente.

## Captura de anuncios

Captura en vivo del 2026-12-06 mediante
`municipio.anuncios_runner.update`, con `manifest._output_dir` establecido en
`evidence/`:

- Resultado: `status=ok`, 6 avisos, 0 clics AJAX, `truncated=false` y
  `complete=true`.
- Páginas: se visitó una página del tablón (`/board/`). La respuesta oficial
  contenía las seis filas y no presentó control «Mostrar más»; no había página
  adicional que recorrer.
- Categorías originales: 5 «Empleo Público» y 1 «Anuncios». No se aplicaron
  filtros. Incluye el aviso no urbanístico «Oficio de Remisión [al Tribunal de
  Instancia/a la Presidencia del Tribunal de Instancia]» (expediente 32/2026,
  procedimiento «Juzgado de Paz»).
- Todos los seis registros exponen título, expediente, procedimiento,
  categoría, descripción, URL individual de vista previa y fecha de publicación.
  La fecha más reciente es 2026-12-03 (2 avisos); hay 3 avisos de 2026-09-30 y
  1 de 2026-09-29. No se dedujeron fechas de los textos descriptivos.
- La página de vista previa constituye el enlace público al documento; en una
  vista revisada se confirmó que la sede sirve el PDF dentro de un `iframe`.
  El tablón no da el enlace al archivo dentro de su fila, por lo que la captura
  mantiene el enlace público estable de vista previa que devuelve el lector
  compartido.
- La sede solo expone avisos vigentes en este listado. La consulta no encontró
  una lista histórica o un archivo público específico adicional; por ello la
  captura completa se refiere al listado público actual, no a avisos retirados.

La evidencia local se conserva en `evidence/`: `anuncios.jsonl`,
`anuncios_state.json` y la página original `board_source.html`. Los registros
nuevos permanecen como `clase: pendiente` y conservan la categoría y el
procedimiento de origen.

## Planeamiento y proyectos

El registro oficial SITEX de Extremadura es una fuente verificable de
instrumentos urbanísticos municipales:

- Índice/consulta: <https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=39079>.
- Detalle oficial: <https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/39079>.
- Registro: «Modificación puntual nº 10 de las Normas Subsidiarias de
  Planeamiento Municipal», ámbito Madroñera, estado «Vigente», referencia
  `NNSS.R-001.M-014`.
- Fechas explícitas en el registro: aprobación definitiva 2015-09-24 y
  publicación de la aprobación definitiva en DOE 2016-06-29. Adjunta los
  documentos oficiales de información pública y aprobación definitiva:
  <http://doe.juntaex.es/pdfs/doe/2015/590o/15081025.pdf> y
  <http://doe.juntaex.es/pdfs/doe/2016/1240o/16060928.pdf>.

El adapter produce el registro como proyecto independiente de los anuncios.
La captura de SITEX devolvió un registro. El servicio no aporta geometría
parcelaria del instrumento; coordenadas y geometría quedan vacías y
`publication_ready` es falso. Esta salida es un snapshot verificado, no una
afirmación de inventario exhaustivo de todas las figuras históricas. No se
verificó un registro público de licencias concedidas.

La evidencia local incluye `proyectos.jsonl` y `sitex_record_source.html`.
`licencias.enabled`, `schedule.enabled` y `geocode.jitter_missing` permanecen
en `false`.

## Validación

Con `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python`:

```text
python -m unittest municipio.test_madronera
Ran 3 tests — OK
```

Los tests cubren el parseo del registro SITEX y fechas explícitas, un aviso
público no urbanístico sin filtrado y la paginación AJAX del lector compartido
con dos páginas.
