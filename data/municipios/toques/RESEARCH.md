# Toques — fuentes municipales

## Tablón de anuncios

- Fuente oficial capturada: [Taboleiro de anuncios da sede electrónica](https://sede.toques.es/sxc/gl/informacion/tablon/index.html). La versión en castellano es el mismo tablón en [Tablón de anuncios](https://sede.toques.es/sxc/es/informacion/tablon/index.html).
- La sede dice que la vista ordinaria muestra los 100 anuncios más recientes y ofrece un buscador por fechas. El buscador oficial devuelve recuentos por intervalo y permite consultar registros anteriores a esos 100. El adaptador consulta intervalos anuales desde el lanzamiento documentado de la sede, 2014-12-18; subdivide automáticamente cualquier intervalo cuyo resultado supere la ventana del buscador. Las páginas de cada aviso enlazan documentos/adjuntos y justificantes de publicación.
- La sede se aloja en la plataforma de sedes de la Deputación da Coruña; la [guía provincial de sedes locales](https://entidadeslocais.dacoruna.gal/sxc/gl) enlaza la sede de Toques. No se encontró un segundo tablón municipal independiente. La portada municipal [sede.toques.es/sxc/gl](https://sede.toques.es/sxc/gl/) también enlaza el mismo tablón.
- El perfil de contratante externo, BOP da Coruña y DOG aparecen como servicios relacionados/enlaces de la sede, pero son fuentes de contratación o boletines generales distintos; quedan fuera del corpus de anuncios municipales dedicado. El tablón oficial sí incluye avisos municipales de contratación cuando se publican allí.

## Captura de evidencia

Captura local ejecutada mediante `municipio.anuncios_runner.update` con `manifest._output_dir` fijado a `evidence/` (2026-12-06). Resultado: **120 avisos**, `complete: true`, `truncated: false`. Se consultaron 13 intervalos anuales (2014–2026) y 120 páginas de detalle: **133 páginas HTTP** en total; el campo `clicks: 13` del estado del runner cuenta las peticiones de listado y no las páginas de detalle. La búsqueda amplia de control reportó 120 resultados en total y limitaba la vista a los 50 más recientes; la búsqueda anual permitió recuperar los 120 registros sin ese recorte. El tablón ordinario ofrece además sus páginas numeradas, incluidas las páginas 1–10 de la vista más reciente.

- Fechas de publicación expresas: 120/120, entre **2014-12-18** y **2026-10-09**. Recuento por año: 2014: 3; 2015: 1; 2019: 6; 2020: 11; 2021: 15; 2022: 11; 2023: 32; 2024: 15; 2025: 16; 2026: 10. No aparecieron registros en los años 2016–2018.
- El detalle aportó descripción en 88 avisos, expediente en 84 y al menos un adjunto enlazado en 115. La identidad pública del emisor aparece en los 120. El tablón no ofrece campos separados de categoría ni procedimiento; se mantienen ausentes y no se deducen del título. Las fechas se copian solo cuando aparecen explícitamente.
- Ejemplos no urbanísticos incluidos: actas y convocatorias de selección de personal, y listas de personas admitidas. La captura no filtra por tema.
- Evidencia guardada en `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`. Los avisos salen con clasificación `pendiente` para la etapa compartida.
- Cobertura: el buscador y el archivo público cubrieron el historial visible desde la apertura de la sede en 2014. Si el Concello conserva anuncios anteriores fuera de esta plataforma, no se localizaron en páginas oficiales accesibles. Los avisos históricos del tablón no necesariamente siguen vigentes.

## Planeamiento y resto de salidas

- Fuente de planeamiento: [SIOTUGA — Urbanismo](https://siotuga.xunta.gal/siotuga/urb), inventario oficial de la Xunta de Galicia. Su registro identifica para el código INE 15083 el **Plan xeral de ordenación municipal**, con fecha expresa **2007-12-21** y estado de planeamiento general adaptado a la LOUG. El adaptador lo conserva en el output normal de proyectos, separado del tablón. El feed acredita el instrumento general vigente, pero no es un inventario municipal exhaustivo de expedientes de modificaciones puntuales.
- No se verificó un registro público fiable de licencias concedidas: `licencias.enabled: false`. No se verificó calendario de obras/ejecuciones: `schedule.enabled: false`. No se inventan coordenadas y `geocode.jitter_missing: false`.

## Pruebas

`/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_toques` ejecutó 3 pruebas correctamente: aviso de empleo (no urbanismo), enlaces de varias páginas y extracción de expediente/adjunto.
