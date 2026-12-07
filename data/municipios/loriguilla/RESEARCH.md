# Loriguilla — INE 46148

Verificación en vivo y captura: 6 de diciembre de 2026. La captura de anuncios
se hizo mediante el lector compartido Gestiona y conserva todos los registros
del tablón público, sin filtrar por materia, categoría ni antigüedad.

## Tablón oficial y cobertura

- [Tablón de anuncios de la sede electrónica del Ayuntamiento](https://loriguilla.sedelectronica.es/board/): HTTP 200; lector compartido de Gestiona.
  Se visitó la página inicial y se siguió una llamada Wicket «Mostrar más»:
  **37 avisos**, 1 clic, `truncated: false` y estado `complete: true`.
  Los 37 registros aportan título, URL de documento, fecha de publicación,
  expediente, procedimiento, categoría y descripción. Fechas documentadas:
  **2010-04-15 a 2026-12-01**. Categorías originales: Anuncios (16), Ayudas y
  Subvenciones (6), Urbanismo (6), Ordenanzas y reglamentos (4), Presupuesto
  (2), Órganos de gobierno (2) y Empleo Público (1). Cada fila contiene su
  enlace oficial `preview-document`; no se infieren fechas de captura como
  fechas de publicación.
- El tablón devuelve contenido antiguo y reciente en el mismo listado, hasta
  2010. No se encontró una página de archivo separada ni páginas adicionales
  expuestas fuera de la paginación «Mostrar más». No hubo fallos de página,
  límites ni truncamiento en la lectura comprobada.
- [Sede electrónica](https://loriguilla.sedelectronica.es/info.0) enlaza el
  tablón y publica además el acceso al [portal de transparencia](https://loriguilla.sedelectronica.es/).
  El acceso directo `/info.0` redirigió en bucle al leerlo anónimamente; no se
  necesitó para la captura porque el tablón `/board/` sí fue público.
- [Noticias municipales](https://www.loriguilla.com/actualidad/noticias) es
  otro canal informativo oficial, pero no es un archivo completo de anuncios
  del tablón y no se añadió como feed de anuncios. Por ejemplo, las noticias
  remiten al tablón para bases y edictos. La sede de [LORISUM](https://lorisum.sedelectronica.es/info.0)
  corresponde a la sociedad urbanística municipal y no al tablón del
  Ayuntamiento; queda fuera del ámbito municipal solicitado.
- El [BOP de Valencia](https://bop.dival.es/) es el boletín provincial general,
  y la [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/)
  es un servicio de contratación separado. No se incorporan esos feeds
  generales; los avisos municipales que el Ayuntamiento publica en su tablón
  sí quedan incluidos. No se encontró un espejo municipal dedicado o archivo
  de ediciones municipales en el BOP que requiriera otra captura.

## Planeamiento y salidas separadas

- [Texto consolidado de planeamiento](https://www.loriguilla.com/texto-consolidado-planeamiento): HTTP 200. La página municipal publica el PGOU
  consolidado, síntesis, índice y planos/documentos del planeamiento. La lectura
  encontró **30 PDF oficiales** bajo el directorio municipal de documentos.
  `proyectos.jsonl` conserva el inventario como un registro de documentación
  urbanística con los 30 enlaces, separado de `anuncios.jsonl`. No se añadió
  una fecha de proyecto: la página indexa documentos y no declara una fecha de
  aprobación/publicación para el registro inventariado. La ficha y sus planos
  no acreditan geometría de proyectos individuales; `publication_ready` es
  false y `geometry_status` es `unavailable`.
- [Página histórica de Planeamiento urbanístico](https://www.loriguilla.com/ayuntamiento/planeamiento-urbanistico): HTTP 200; presenta un anuncio
  antiguo de aprobación definitiva y un documento BOP de 2010, no un registro
  actualizado completo de actuaciones. Sirve de contexto, no como feed adicional.
- No se verificó un registro público y fiable de licencias concedidas.
  `licencias.enabled` queda en false; no se habilita calendario porque no se
  identificó una fuente de ejecución/programación. No se inventan coordenadas
  ni se aplica jitter a ubicaciones ausentes.

## Validación y evidencia

- `/home/pablo/.local/state/homes-luna-municipios/jobs/loriguilla/1/workspace/evidence/anuncios.jsonl`:
  salida de `municipio.anuncios_runner.update`, 37 filas; todas quedan con
  `clase: pendiente`.
- `.../evidence/anuncios_state.json`: `complete: true`, un clic y 37 filas.
- `.../evidence/proyectos.jsonl`: una salida de planeamiento con 30 documentos.
- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_loriguilla`:
  4 pruebas correctas, incluyendo un aviso no urbanístico y recorrido de más de
  una página con respuestas simuladas deterministas.

La cobertura comprobada incluye todas las filas que el tablón oficial mostró
en la lectura pública y el inventario documental de planeamiento que la página
municipal expone. No afirma capturar anuncios eliminados del tablón ni feeds
generales provinciales/de contratación.
