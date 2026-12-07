# Zaratamo — INE 48097

## Fuentes oficiales de anuncios

- Índice general del tablón: <https://www.zaratamo.eus/es-ES/Tramites/tablonanuncios/Paginas/default.aspx>.
- Tablón municipal: <https://www.zaratamo.eus/es-ES/Tramites/tablonanuncios/ayuntamiento/>.
  La página pública “Últimos Anuncios” lista las publicaciones municipales vigentes.
- Índice general del tablón: <https://www.zaratamo.eus/es-ES/Tramites/tablonanuncios/>.
- Categorías municipales verificadas: `otros.aspx`, `otras.aspx`, `ordenanzas.aspx`
  y `actividadesmunicipales.aspx` bajo
  <https://www.zaratamo.eus/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/>.
- Archivo público: <https://www.zaratamo.eus/sitemap.xml>, que referencia
  <https://www.zaratamo.eus/sitemap0.xml> y
  <https://www.zaratamo.eus/sitemap_mobile0.xml>. El crawler recorre ambas páginas
  del sitemap index, deduplica sus URLs y visita los detalles españoles archivados
  bajo `Tramites/tablonanuncios/ayuntamiento/Paginas/YYYYMMDD-anuncio-NN.aspx`.
  La variante móvil repite las URLs del sitemap principal.
- Lista oficial adicional: <https://www.zaratamo.eus/es-ES/Ayuntamiento/Actividad_municipal/Bandos_anuncios/Paginas/Bandos.aspx>
  (“Bandos”), con publicaciones municipales adjuntas. Se incluyen sus documentos
  PDF además de los avisos del tablón.

El portal oficial se identifica como sede municipal en la ordenanza publicada en
el BOB 237 de 2025-12-11. El BOB general se menciona como fuente útil para consultar
publicaciones oficiales del Ayuntamiento, pero no se ingiere como feed: no es un
archivo municipal dedicado. La contratación pública independiente tampoco se
incluye. La ficha de entidad local del Gobierno Vasco identifica la web oficial
municipal como `www.zaratamo.eus`.

## Captura en vivo

Captura anónima, de solo lectura, ejecutada el 2026-12-06 mediante
`municipio.anuncios_runner.update` con `manifest._output_dir` en el directorio
`evidence/`. El lector hizo 23 peticiones públicas: el índice de sitemap y sus dos
documentos, los índices general y municipal del tablón, las cuatro páginas de
categoría, los 13 detalles españoles expuestos en el archivo y la página Bandos.
Los documentos del sitemap móvil duplicados fueron deduplicados. Resultado: 17
avisos únicos en la captura local; 13 registros de detalle del tablón y 4
publicaciones/documentos en Bandos. No se observaron páginas fallidas ni bucles.
Las categorías originales suman 10 `Otros`, 3 `Ordenanzas generales, fiscales y
reglamentos` y 4 `Bandos y anuncios`. En los 13 detalles del tablón, el inicio de
vigencia va de 2024-04-16 a 2026-11-25 y el fin de vigencia de 2024-04-29 a
2026-12-31. El sitio no etiqueta el inicio como fecha de publicación, así que se
conserva bajo `fecha_inicio_vigencia`; `fecha_publicacion` queda vacío. Los cuatro
documentos de Bandos no muestran fechas. La
captura conserva 30 enlaces de adjuntos en total: 26 enlaces desde detalles del tablón
y 4 documentos de Bandos. Los detalles proporcionan remitente, categoría y periodo
de vigencia; cada registro contiene URL pública de origen. Expediente y procedimiento
no aparecen expresamente en las páginas consultadas y quedan vacíos.

Las fechas de `lastmod` del sitemap son de modificación y no se usan como fechas de
publicación. Las publicaciones de Bandos no muestran una fecha acreditada en la lista;
sus fechas quedan vacías. La carpeta SharePoint `/TablonDocumentos/` deniega el
listado de directorio (403), pero los enlaces de documentos concretos permanecen
capturados como evidencia; no se intentó acceder con credenciales.

La captura cubre la exposición actual y las páginas de aviso todavía ofrecidas por
el sitemap público. No acredita un archivo histórico completo fuera de ese índice.
La ordenanza municipal dice que el tablón de edictos electrónico debe ser público y
estar en la sede; la página oficial actual responde públicamente. No se halló un feed
fiable de expedientes de planeamiento. Por ello `proyectos.enabled: false` y las
licencias y agenda siguen desactivadas.

## Salidas y validación

- Captura: `evidence/anuncios.jsonl` y `evidence/anuncios_state.json`.
- Fuentes de contexto: [BOB 237/2025 (ordenanza de sede)](https://www.bizkaia.eus/lehendakaritza/Bao_bob/2025/12/11/II-7173_cas.pdf),
  [Gobierno Vasco, ficha de Zaratamo](https://www.euskadi.eus/entidad-local/zaratamo/web01-a2tokiad/es/).
- Pruebas deterministas: `python -m unittest municipio.test_zaratamo`.
