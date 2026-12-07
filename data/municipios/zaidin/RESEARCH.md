# Zaidín (Huesca) municipal sources

## Notice capture

Primary source: [official Zaidín electronic office](https://zaidin.sedipualba.es/default.aspx), using its [Tablón de anuncios](https://zaidin.sedipualba.es/tablondeanuncios/) and official [RSS feed](https://zaidin.sedipualba.es/tablondeanuncios/tablon_rss.aspx). The home page links “Ver todos los anuncios” directly to the board. The board is a Sedipualba-hosted dedicated municipal notice list for Ayuntamiento de Zaidín (entity 22254), not a general provincial publication feed.

The live read on 2026-12-06 visited the board list, the RSS endpoint and four notice detail pages (six HTTP pages total). The list showed four notices and no next-page control; RSS contained the same four notice identifiers. Their union after deduplication was four notices. The reader also follows explicit next-page links if later pages are exposed. The run completed with `truncated=false` and `complete=true`; state is saved in `evidence/anuncios_state.json`, and records in `evidence/anuncios.jsonl`.

| Title | Publication date | Exposure end | Announcement code | Attachments |
| --- | --- | --- | --- | ---:|
| BOP Nº233 (04/12/2026) \| Convocatoria para la cobertura de la vacante de Juez de Paz titular | 2026-12-04 | 2026-12-24 | 84424 | 1 |
| Anuncio de Adjudicación (PLACE) \| Contrato de Obras - Anexo de WC y Adecuación de Espacio Exterior | 2026-12-03 | 2027-01-07 | 84373 | 1 |
| Acta de la Sesión extraordinaria 2/2026 del Pleno del Ayuntamiento de Zaidín | 2026-11-11 | 2026-12-15 | 83345 | 1 |
| Resolución por la que se resuelve la enajenación onerosa de bien patrimonial \| Adjudicación | 2026-10-16 | 2026-12-15 | 82132 | 1 |

Dates are given by the list as an exposure interval; RSS independently supplies publication dates. The detail pages expose announcement codes and attachment download/view links. They did not expose a populated description, original category or procedure field for the four captured notices. All four include an attachment. IDs are stable hashes of the Sedipualba notice identifier.

The board offers “Obtener certificados de publicación” (`/tablondeanuncios/default.aspx?pub=false`), which is a certificate lookup, not a public archive of notices. No public historical archive or additional municipal notice mirror was exposed through the official sede navigation checked. The RSS and board currently expose the same live list. The [BOP Huesca](https://www.dphuesca.es/boletin-oficial-de-la-provincia) and [Plataforma de Contratación del Sector Público](https://contrataciondelestado.es/) are useful independent references, but are not incorporated: they are general provincial/procurement feeds, outside the municipal board capture. Their notice links may also appear in municipal board attachments.

## Planning and other output

The official [ICEARAGON municipal data page for Zaidín](https://icearagon.aragon.es/fichaDescarga/fichaDescarga_22254.html) identifies municipal urban-planning geodata (soil classification and global use), and the [Government of Aragon Huesca Planning Council](https://www.aragon.es/urbanismo/consejo-de-urbanismo-de-huesca) publishes council material. The latter is a provincial council archive, not a verified municipal project feed; ICEARAGON exposes reference geodata, not a current list of published municipal planning procedures. The current planning source does not provide a reliable feed of Zaidín planning projects suitable for the normal projects output, so `proyectos.enabled=false`. This is a feed-coverage limitation, not a claim that the municipality has no planning instruments. Licences and schedule remain disabled; missing-coordinate jitter is disabled.
