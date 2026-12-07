# Fuencaliente — INE 13042

Verificación y captura local en diciembre de 2026. La captura de anuncios es una
unión de tres publicaciones oficiales municipales; se conservan todas las materias
y las nuevas filas quedan `pendiente` para clasificación posterior.

## Fuentes de anuncios verificadas

- [Tablón vigente de la Sede Electrónica](https://fuencaliente.sedelectronica.es/board/)
  — Gestiona, HTTP 200. La lectura en vivo encontró **6 avisos** en una página,
  sin botón «Más publicaciones» ni paginación adicional. Incluye categorías como
  Empleo Público y Anuncios. El lector compartido conserva los campos publicados:
  título, expediente, procedimiento, categoría, descripción, URL de documento y
  fecha de publicación. Las seis fechas explícitas observadas van de
  `2026-07-30` a `2026-12-01`.
- [Bandos y edictos del Portal de Transparencia](https://fuencaliente.sedelectronica.es/transparency/fb91ae1c-7a22-4e99-b8db-e1e509982d70/)
  — Archivo público Gestiona. Se recorrieron la portada y los grupos mediante
  sesiones Wicket, **35 páginas en total**: Bandos 2026 (12 documentos), 2025 (4),
  2024 (6), Expedientes y anuncios generales (8 avisos/10 adjuntos), Cifras de
  electores (1) y Bases/convocatorias de concursos de participación y cultura
  (11). Resultado: **42 avisos** con sus enlaces de documento. El portal no da
  fecha de publicación en estas fichas; no se asignó una a partir del título.
- [Tablón antiguo del sitio municipal](https://fuencaliente.es/component/content/article/tablon-de-anuncios?Itemid=101&catid=26%3Atablon)
  — HTTP 200, una página con **52 documentos** enlazados. La propia página avisa
  que dejó de actualizarse el `2022-03-16` y remite a
  `https://www.fuencaliente.es/ayuntamiento/tablon-de-anuncios`; ese destino da
  HTTP 404. El archivo antiguo se conserva como cobertura histórica, con el
  encabezado temático visible en la página, título del enlace y URL del PDF u otro
  documento. No expone fechas de publicación fiables.

## Resultado y límites

La captura real mediante `municipio.anuncios_runner.update` escribió
`evidence/anuncios.jsonl` y `evidence/anuncios_state.json`: **100 avisos únicos**
(6 del tablón vigente, 42 del archivo de transparencia y 52 del tablón antiguo),
**101 adjuntos** registrados y `complete: true`. Se hicieron 37 cargas de página
HTTP en total: una del tablón, 35 del archivo de transparencia y una del tablón
antiguo; la sede no expuso más páginas para el tablón vigente. El agregado devolvió
`clicks: 36` porque el lector cuenta las 35 páginas adicionales de transparencia y
la lectura histórica. Se deduplican documentos coincidentes por el ID estable de
Gestiona cuando existe UUID. Todas las filas conservan `origen_fuente`; la
clasificación compartida las dejó en `pendiente`.

La página municipal promociona la nueva sede y enlaza su tablón. No se encontró un
archivo municipal posterior en el destino que anuncia el tablón antiguo. La Sede
también enlaza el tablón general de la Junta de Comunidades, pero no se incorporó:
es un tablón regional general, no un espejo municipal dedicado. No se añadió el
BOP de Ciudad Real ni el perfil de contratación general, que son feeds distintos
según el alcance de captura.

## Planeamiento y configuración

[Urbanismo del Ayuntamiento](https://fuencaliente.es/urbanismo/) responde HTTP 200
y ofrece páginas de catálogo de planos/documentos de las Normas Subsidiarias. El
portal de transparencia también muestra categorías de planeamiento y normativa.
Son archivos documentales, pero no se verificó un feed fiable de actuaciones o
expedientes urbanísticos municipales; por eso `proyectos.enabled: false` y no se
crean proyectos a partir de hojas de planeamiento. `licencias.enabled: false`,
`schedule.enabled: false` y `geocode.jitter_missing: false`.

## Validación

- `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_fuencaliente -v` — **4 pruebas correctas**. Cubren avisos no urbanísticos, paginación de dos páginas en Gestiona, extracción del archivo histórico, campos de documento e identidad deduplicable.
- Ejecución en vivo de `update` con `manifest._output_dir` establecido en `evidence/` — `status: ok`, 100 filas, `truncated: false`.
