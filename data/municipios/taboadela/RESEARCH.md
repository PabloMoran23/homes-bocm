# Taboadela — INE 32079

## Official sources

- Municipal electronic notice board: <https://taboadela.sedelectronica.gal/board/>.
  The municipal homepage links to the same official sede. The sede HTML identifies
  the platform as esPublico Gestiona.
- Sede homepage: <https://taboadela.sedelectronica.gal/info.0>.
- Municipal homepage: <https://concellodetaboadela.com/>. Its links include the
  electronic sede, transparency portal and contractor profile.
- Municipal planning page: <https://concellodetaboadela.com/urbanismo/>. It links
  the PXOM document at
  <https://concellodetaboadela.com/wp-content/uploads/2022/11/26629ME0023.pdf>
  and the Xunta SIOTUGA inventory at
  <http://www.planeamentourbanistico.xunta.es/siotuga/inventario.php?inv=1&idconcello=32079>.

## Notice capture

Live read on 2026-12-06 using the shared `municipio.gestiona_board.read_board`
through `municipio.anuncios_runner.update`. The board returned HTTP 200 and six
notice rows. The reader visited the board page once, found no “Mostrar máis”
pagination control, and reported `clicks: 0`, `truncated: false`; there were no
page failures or duplicate rows. The visible board included an inmatriculation
edict, a jury-list notice, and three COOPEROU subsidy publications, among other
items. No subject filter was applied. All six captured rows preserve the official
preview-document URL, Gestiona document UUID, title, expediente, procedure,
original category, description, and publication date where shown. Dates are
source-provided and normalized as ISO dates. No end dates or attachment links
were present in the list rows. Captured publication dates were 2026-11-26
(one notice), 2026-10-16 (four notices), and 2025-01-02 (one notice). The six
rows include expediente 7/2026 and 46/2026 (four notices) and 451/2024; the
original categories are `Anuncios` and `Axudas e Subvencións`, and procedures
are `Procedemento Xenérico` and `Subvencións Solicitadas a Outra Administración`.

The homepage's board preview and the dedicated `/board/` page expose the same
notice-board service. No separate public historical archive or additional
municipal board was linked from the official site during this check. The general
Boletín Oficial da Provincia de Ourense and the Galicia contractor profile are
separate services, not included in this municipal-board capture. The municipal
website's `Publicacións concello` navigation item resolves to the homepage rather
than a separate notice archive.

## Planning and other feeds

The municipal urbanism page exposes an official PXOM document and an official
Xunta SIOTUGA inventory link. These provide planning-document coverage, but no
reliable active municipal project/expediente feed was verified, so
`proyectos.enabled` is false. No public granted-licence register was verified;
`licencias.enabled` is false. The links are recorded above for follow-up and are
distinct from the announcement capture. Schedule ingestion remains disabled and
missing-coordinate jitter is false.

## Validation and evidence

- `python -m unittest municipio.test_taboadela`: parser and multi-page reader
  tests pass, including a non-urbanism employment notice and a two-page capture.
- A live `anuncios_runner.update` capture was written under the job's `evidence/`
  directory with the manifest output directory overridden to that location.
- Captured row count: 6. The capture state reports complete; dates and available
  source metadata are retained in `anuncios.jsonl`.
