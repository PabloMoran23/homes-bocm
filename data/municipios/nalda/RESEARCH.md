# Nalda: fuentes y captura

## Tablón municipal

- Tablón oficial y fuente de captura: <https://nalda.sedelectronica.es/board/>.
- La sede de Nalda es Gestiona (`nalda.sedelectronica.es`). El manifest habilita
  `anuncios.enabled: true` y fija la URL del tablón; `anuncios_runner.update`
  utiliza el lector compartido, conserva los metadatos del catálogo y marca las
  nuevas filas como pendientes de clasificación.
- Captura en directo verificada el 2026-12-06: 7 anuncios, 0 clics de
  paginación, `truncated: false`, `complete: true`. Se consultó una página del
  listado y el lector no encontró botón «Más publicaciones» en la respuesta del
  tablón. No se detectaron fallos, límites ni páginas omitidas. El listado de
  inicio de la sede muestra también «Más publicaciones» cuando aplica, lo cual
  corresponde al paginador del lector compartido.
- La captura está preservada en `evidence/anuncios.jsonl` y
  `evidence/anuncios_state.json`.
- Los 7 registros incluyen identificador estable de Gestiona/documento, URL
  pública de vista previa, título, expediente, procedimiento, categoría,
  descripción y fecha de publicación. Las fechas explícitas recuperadas abarcan
  2026-07-17 a 2026-11-11. No se publicaba fecha de fin ni enlaces de adjuntos
  separados en las filas. Los registros cubren ordenanzas fiscales y avisos
  generales, incluidos bandos; no se filtró por tema.
- Páginas/documentos son accesibles desde los enlaces públicos `preview-document`
  guardados en la captura. El sitio municipal <https://ayto-nalda.es/> contiene
  noticias, pero no se verificó allí otro tablón o archivo de anuncios.
- El BOR de La Rioja publica anuncios municipales, pero es un boletín provincial
  general y queda fuera de esta captura. No se halló un archivo municipal
  dedicado alojado por la diputación u otro mirror oficial específico de Nalda.

## Planeamiento y otros flujos

- La página del SIU del Gobierno de La Rioja para Nalda es
  <https://siu.larioja.org/mapa_municipio.php?cod_ine=103>. El portal regional
  describe el SIU como inventario de planeamiento municipal vigente,
  modificaciones y desarrollos:
  <https://www.larioja.org/territorio/es/ordenacion-territorio-urbanismo/siu-sistema-informacion-urbanistica>.
- La consulta SIU y su página informativa devolvieron HTTP 403 con desafío
  anti-bots durante esta verificación; no se pudo validar una lista extraíble,
  registros individuales ni fechas. Por ello `proyectos.enabled: false` y no se
  inventa una salida municipal de proyectos. El acceso a SIU es un enlace útil
  para consulta manual, no un feed capturado. El Plan General Municipal de Nalda
  fue publicado en BOR en 2011, pero el BOR general no sustituye un feed actual
  de modificaciones/desarrollos.
- `licencias.enabled: false`, `schedule.enabled: false` y
  `geocode.jitter_missing: false` conforme al alcance; no se verificó un
  registro público de licencias ni una fuente de agenda.

## Validación

- `python -m unittest municipio.test_nalda` (con el Python del lote indicado):
  2 tests pasan. Incluyen un bando no urbanístico con categoría/procedimiento y
  fecha, además de un caso determinista con dos páginas que verifica que el
  lector sigue el enlace de paginación y une ambos registros.
- Captura en vivo mediante `municipio.anuncios_runner.update` con
  `manifest._output_dir` apuntando a `evidence/`: `status=ok`, 7 filas,
  completa.
