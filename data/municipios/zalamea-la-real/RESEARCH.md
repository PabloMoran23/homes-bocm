# Zalamea la Real: research and capture

## Official notice sources

- **Current official electronic notice board (Gestiona):**
  <https://zalamealareal.sedelectronica.es/board/>. The municipality's [electronic
  office landing page](https://zalamealareal.sedelectronica.es/info.0) links
  the Tablón de anuncios and displays its current notices. The board rows expose
  document preview URLs, publication date, expediente, procedure, category,
  description and title. The shared `municipio.gestiona_board.read_board`
  reader is configured for this official URL and handles its Wicket “Mostrar
  más” pagination. The live board response contained four rows and no “Mostrar
  más” control, so the complete capture required zero AJAX page requests.
- **Municipal public publications archive:**
  <https://www.zalamealareal.es/es/area-de-edicion-noticias-tramites-varios-y-eventos/publicaciones-oficiales/>.
  The landing page links nine official publication sections: Hojas informativas,
  Perfil del Contratante, Trámites, Tablón de Anuncios, Bandos municipales,
  Presupuestos, Ordenanzas, Convocatorias de Plenos and Actas de Plenos. I
  opened the landing page and each linked section page. Their section records
  date from 2016 and are directory/reference entries (for example, Tablón de
  Anuncios links back to the e-sede); the additional 2020–2021 article teasers
  are shared news/sidebar items repeated across categories, not category
  records or a notice archive. This CMS does not expose a page of older
  electronic-board documents. The Perfil del Contratante section's linked
  legacy page returns a “Página no encontrada” page. The current procurement
  service, where one exists, is a separate feed and is not included here.
- No dedicated municipal Diputación mirror or public historical archive of
  Gestiona board notices was found. The general Boletín Oficial de la Provincia
  de Huelva was not treated as this municipal board.

## Live capture

On 2026-12-06, `municipio.anuncios_runner.update` wrote the capture to
`evidence/` using `manifest._output_dir`:

- Status `ok`; 4 notices; `clicks: 0`; `truncated: false`; state `complete: true`.
- Every row retains its globally stable Gestiona ID, official preview URL,
  title, publication date, expediente, procedure, original category and
  description. No end date or attachment link was exposed in the board rows.
- Explicit publication dates and available metadata:

  | Date | Title | Procedure | Category | Expediente |
  | --- | --- | --- | --- | --- |
  | 2026-12-01 | Anuncio de la convocatoria | Convocatoria de La Junta de Gobierno Local | Órganos de gobierno | JGL/2026/28 |
  | 2026-11-30 | ANUNCIO_ RESULTADO FASE OPOSICION | Selecciones de Personal y Provisiones de Puestos | Anuncios | 115/2026 |
  | 2026-11-25 | Anuncio de la convocatoria | Convocatoria de El Pleno | Órganos de gobierno | PLN/2026/13 |
  | 2025-02-14 | LISTA DEFINITIVA DE CANDIDATOS AL JURADO PARA EXPOSICIÓN EN TABLÓN DE ANUNCIOS HASTA EL 31 DE DICIEMBRE DE 2026 | Procedimiento Genérico | Anuncios | 132/2024 |

The employment selection result demonstrates capture is not restricted to
urbanism. These are all rows exposed by the current board. The board does not
offer an accessible historical archive, so prior removed notices cannot be
captured from this source. The old municipal CMS sections are not a substitute
for that archive; their only useful current link points users to the e-sede.
No municipal current planning feed was verified, so `proyectos.enabled` is
false. Licences and schedule are disabled, and missing geocodes are not jittered.

## Test evidence

`python -m unittest municipio.test_zalamea_la_real` passes. Tests cover a
non-urbanism notice and a deterministic two-page Wicket response, including the
stable document links, original metadata and completion state.
