# Sahagún: notice and planning sources

## Notice capture

The current live capture ran through `municipio.anuncios_runner.update` with
`manifest._output_dir` set to `evidence/`. It returned `status=ok`, 91 unique
rows, `truncated=false`, and all 91 rows are pending classification.

| Official source | Pages visited | Rows |
| --- | ---: | ---: |
| [Sahagún electronic notice board](https://sahagun.sedelectronica.es/board/) | 1 initial page + 8 “Mostrar más” requests (9 result pages) | 88 |
| [Municipal website notice archive](https://www.aytosahagun.es/ayuntamiento/tablon-de-anuncios/index1.html) | 1 archive list + 3 linked notice detail pages | 3 |
| **Deduplicated union** |  | **91** |

The municipal [Bandos y Anuncios landing page](https://www.aytosahagun.es/ayuntamiento/tablon-de-anuncios/index.html?page=1)
links to both the electronic board and the separate web archive. The web archive
exposed three records: “CONSULTA PÚBLICA PREVIA” (2020-07-28), “APROBACIÓN
ORDENANZA FISCAL REGULADORA DE LA TASA POR RECOGIDA, ALMACENAMIENTO, DEPÓSITO Y
TRATAMIENTO DE RESIDUOS DE CONSTRUCCIÓN Y DEMOLICIÓN (RCDs) EN EL AYUNTAMIENTO DE
SAHAGÚN” (2020-02-18), and “Utilización y acceso al gimnasio municipal”
(2016-01-11). Each linked detail page was visited; their source links yielded
1, 2, and 3 attachments respectively. The archive had no exposed next-page link.
Its visible previous/page navigation leads to the landing page, not another
archive page.

The electronic board's 88 records had explicit publication dates from
2026-05-08 through 2026-12-04. The three web archive dates are older, so the
union's date range is 2016-01-11 through 2026-12-04. All 91 records have an
explicit publication date; none has an explicit end date. The 88 Gestiona rows
include expediente, procedure, category, and description, plus the source
document preview URL. The three web archive rows include their original detail
URLs, publication dates, and available attachment URLs (1, 2, and 3 links);
that archive does not publish category or procedure fields. No dates were
inferred.

The configured adapter reads the electronic board with the shared
`municipio.gestiona_board.read_board` reader, then reads the municipal website
archive and any exposed next pages. The official landing page confirms these
are separate municipal lists. The adapter merges exact title/date mirrors
between lists and retains distinct source IDs.

The [general Boletín Oficial de la Provincia de León](https://bop.dipuleon.es/)
and the [municipal profile of the contractor](https://www.aytosahagun.es/perfil-del-contratante/)
are useful official links, but are separate provincial-gazette and procurement
feeds. They are outside this municipal-board capture. The Ayuntamiento states
that the municipal electronic sede and town-hall notice board publish notices;
its legal notice also identifies official gazettes and municipal boards as
authentic publication channels. No dedicated Sahagún BOP issue archive was
found. This capture is complete for the two official municipal notice lists
linked from the Ayuntamiento's notice landing page; it makes no claim to capture
unrelated provincial or procurement feeds.

## Normal planning output

The Ayuntamiento's [Normas Urbanísticas page](https://www.aytosahagun.es/ayuntamiento/urbanismo/)
links to both official PLAU sources for Castilla y León: the [approved planning
archive](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlau.do?bInfoPublica=N&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=139)
and the [planning information-public feed](https://servicios.jcyl.es/PlanPublica/searchVPubDocMuniPlai.do?bInfoPublica=S&pager.sortname=fPublicacion&pager.sortindex=-3&provincia=24&municipio=139).
Both queries are constrained to province 24 and municipality 139 (INE 24139).
The current live parser read both source pages: the approved archive returned
11 records and the information-public query returned zero. It wrote the 11
approved planning records to `evidence/proyectos.jsonl`; all have explicit
publication and agreement dates (publication dates 2004-04-21 through
2024-02-29), and 10 expose PLAU document/file links. These planning records
remain in the normal projects output, distinct from notice capture. No geometry
is supplied by this inventory.

Licences remain disabled because no reliable public municipal licence register
was verified. The provincial BOP is a useful source for notices that are also
legally published there, but it is a general provincial gazette, not a
Sahagún-dedicated gazette feed.

## Coverage and validation

- Notice capture: 91 rows; 88 electronic-board rows and 3 municipal-archive rows;
  9 Gestiona result pages and 4 municipal website pages (one list plus three
  details) visited; no pages failed and `truncated=false`.
- Planning capture: 11 records from the two official PLAU source pages.
- Tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_sahagun` — 3 tests passed.
- Partial coverage: none observed in this capture. BOP and procurement feeds are
  separate services and are intentionally not treated as missing municipal
  board pages.
