# Coirós — INE 15027

Verificado en lectura pública el 2026-12-06. El tablón oficial devolvió avisos y
el lector completó la captura sin truncamiento. Todas las filas nuevas quedan
pendientes de clasificación por el pipeline compartido.

## Tablón municipal

- [Tablón en castellano](https://sede.coiros.es/sxc/es/informacion/tablon/index.html)
  — fuente principal configurada en el manifest. La portada de la sede enlaza
  este tablón bajo «Tablón de anuncios». Es una sede de Coirós alojada bajo el
  dominio municipal `sede.coiros.es` y servida por la plataforma de la
  Deputación da Coruña.
- [Taboleiro en galego](https://sede.coiros.es/sxc/gl/informacion/tablon/index.html)
  — vista oficial paralela. Se comprobó que las cuatro páginas de archivo
  contienen los mismos 33 identificadores de anuncio que la vista castellana;
  se conserva una sola copia deduplicada de cada aviso.
- Cada ficha publica su categoría/departamento, fecha, título y, según el aviso,
  expediente, procedimiento, descripción y documentos adjuntos. Los enlaces a
  los documentos y justificantes de publicación permanecen en la sede oficial.
- El perfil del contratante es un servicio distinto; no se usa como sustituto
  del tablón. El enlace general al BOP de A Coruña también queda fuera del
  alcance. Los anuncios municipales publicados en el tablón sí se capturan,
  cualquiera que sea su tema.

## Cobertura de la captura

Ejecución de `municipio.anuncios_runner.update` con `manifest._output_dir` en
`evidence/`, usando el lector adaptador:

- Listados visitados: páginas 1–4, con 10, 10, 10 y 3 entradas (**33** en total).
- Fichas públicas visitadas: **33**. La paginación se descubre desde los
  enlaces del propio tablón; se completaron 3 avances desde la página inicial.
- Resultado: **33 avisos**, `truncated: false`, `complete: true`.
- Fecha de publicación explícita: 33/33; 24 fechas distintas, desde
  `2014-12-18` hasta `2026-12-02`.
- Categoría original mostrada: 33/33. Expediente explícito: 16/33.
  Procedimiento publicado: 23/33. Descripción adicional: 4/33.
  Enlaces de adjuntos oficiales: 28/33.
- No se ha inferido fecha de fin ni se han convertido fechas de captura o de
  documentos en fechas del anuncio. Los anuncios históricos de la sede que no
  publican expediente, procedimiento o adjuntos conservan los campos ausentes.

La evidencia de salida está en `evidence/anuncios.jsonl` y
`evidence/anuncios_state.json`. Una página o ficha que falle, un ciclo de
paginación o superar el límite de 100 páginas marca la lectura como truncada;
la captura observada no tuvo esos fallos. Una futura respuesta vacía sin
confirmación expresa de la sede también se tratará como incompleta.

## Planeamiento y licencias

La [página municipal de Urbanismo](https://concellocoiros.com/departamentos/urbanismo/)
y su [descarga de documentos](https://concellocoiros.com/departamentos/urbanismo/descarga-documentos-urbanismo/)
exponen documentos del PXOM y de su modificación puntual n.º 4. La sede también
enlaza el [Plan Xeral de Ordenación Municipal](https://sede.coiros.es/sxc/es/portal_transparencia/Institucional_Organizativa/Planes_y_Programas/Planes_Programas.html).
Son documentos de planeamiento y noticias/anuncios puntuales, no un inventario
fiable y actualizado de proyectos o actuaciones urbanísticas individuales; por
eso `proyectos.enabled: false`. Los anuncios de planeamiento que se publiquen
en el tablón quedan incluidos en la captura general. No se verificó un registro
público de licencias concedidas, así que `licencias.enabled: false`.

## Validación

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_coiros -v`
— 2 pruebas correctas. Incluyen una convocatoria social ajena a urbanismo y
una segunda página de listado.
