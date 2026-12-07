# Trigueros — INE 21070

## Official notice sources

- [Municipal website](https://www.trigueros.es/es/) links to the electronic
  headquarters and its “Tablón de Anuncios”. [Atención al Ciudadano](https://www.trigueros.es/es/areas-tematicas/atencion-al-ciudadano/)
  states that the municipal office manages the notice board.
- [Official electronic headquarters notice board](https://trigueros.sedelectronica.es/board/)
  is a Gestiona board. It is the municipal publication list configured in the
  manifest and is read by `municipio.gestiona_board.read_board`; no topic or date
  filters are applied. The list shows document, expediente, procedure, category,
  description and publication date. Notice links resolve to official
  `preview-document` URLs.
- The board response captured on 2026-12-07 contained 8 notices, dated
  2026-10-14 through 2026-12-02. All 8 include a title, official document URL,
  expediente, original category, procedure, description and publication date.
  The page did not expose a “Mostrar más”/pagination control, archive link or
  end dates. The reader visited the initial board page once (0 Wicket clicks),
  returned `truncated: false`, and wrote `complete: true`. `evidence/anuncios.jsonl`
  and `evidence/anuncios_state.json` preserve this local capture. It includes
  non-urbanism publications such as employment notices as well as other edicts.
- The electronic headquarters root (`https://trigueros.sedelectronica.es/`) and
  `/info.0` returned an infinite redirect in the live Python client. An indexed
  headquarters page showed a “Más publicaciones” button, but its destination
  could not be verified from the live response. The accessible dedicated board
  itself had no such control and was captured successfully. This is a possible
  gap for any additional homepage-only summary/history beyond the board list.
- The municipality links to the [Boletín Oficial de la Provincia de Huelva](https://sede.diphuelva.es/).
  It is a general provincial gazette, not a dedicated Trigueros municipal board
  or issue archive, so it is outside this municipal capture. The municipal
  [Perfil del Contratante](https://www.trigueros.es/es/ayuntamiento/perfil-del-contratante.html)
  is a separate procurement service and is also outside the notice-board feed.

## Planning and licences

- The municipal [Urbanismo page](https://www.trigueros.es/es/areas-tematicas/urbanismo/)
  links to a [P.G.O.U. page](https://www.trigueros.es/es/areas-tematicas/urbanismo/pgou/).
  The latter is a descriptive page without a downloadable plan, municipal
  expediente inventory or a list of concrete planning projects. A
  [transparency entry](https://www.trigueros.es/es/gobierno-abierto/portal-transparencia-dph/resultados-de-transparencia/Esta-publicado-el-Plan-General-de-Ordenacion-Urbana-PGOU-y-los-mapas-y-planos-que-lo-detallan.-00057/)
  says the PGOU and maps are published but does not expose a reliable feed of
  instruments or projects. `proyectos.enabled` is therefore false, with that
  coverage limitation recorded in the manifest. No planning records or dates
  were inferred. `licencias.enabled` is false because no public granted-licence
  register was verified. Schedule is disabled and missing-coordinate jitter is
  false.

## Validation and capture

- `python -m unittest municipio.test_trigueros`: 2 tests passed. They cover an
  employment notice and two-page reader pagination with distinct documents.
- Live `municipio.anuncios_runner.update` on 2026-12-07 wrote 8 pending notices
  to the supplied evidence directory; result: `status=ok`, `clicks=0`,
  `truncated=false`.
- This environment's default Python TLS validation rejected the official
  headquarters certificate chain. The shared Gestiona reader was configured
  with its supported `insecure_ssl: true` option for the read-only capture.
  No login, write action or access restriction was bypassed.
