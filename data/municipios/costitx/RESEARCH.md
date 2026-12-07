# Costitx: official notices and planning sources

## Notice capture

The adapter unions all notices from both publicly accessible, dedicated municipal announcement lists:

1. **Ajuntament de Costitx e-sede, Gestiona notice board**: [https://costitx.sedelectronica.es/board/](https://costitx.sedelectronica.es/board/). The shared `municipio.gestiona_board.read_board` reader handles the board and any Wicket “Mostrar más” pagination. The live capture visited the initial board page; it contained one row and exposed no further-page control. It preserved the source document URL, title, expediente `441/2026`, procedure `Disposicions Normatives`, category `Anuncis`, description, and publication date `2026-11-03`.
2. **Ajuntament website announcement archive**: [https://ajcostitx.net/ca/anuncis](https://ajcostitx.net/ca/anuncis). The public list currently reports `1 anuncis trobats`; its date and keyword fields were left blank. The adapter follows its visible pager links and visits each linked notice detail page to retain documented dates and attachment links. The live capture visited the list and the detail [Tarifa reduïda](https://ajcostitx.net/ca/anuncis/tarifa-reduida), preserving its publication date `2020-01-29` and its [PDF attachment](https://ajcostitx.net/sites/cilma_costitx/files/2020-01/Image290120083732.pdf).

The two lists yielded **2 unique notices**, with dates `2026-11-03` and `2020-01-29`. Both are left `pendiente` for the shared classification pipeline. Capture finished with `truncated: false` (`complete: true`); no pagination links appeared in the live archive page. The archive's form exposes date/keyword search, but no filters were submitted. It labels its current result count as one, so the public archive does not expose additional rows during this capture.

The dedicated municipal notice board is the announced scope. The general [BOIB](https://www.caib.es/eboibfront/) is not a dedicated Costitx issue archive and is not merged as another feed. The municipal [Perfil del contractant](https://ajcostitx.net/ca/contractes) is a separate procurement service and is not treated as an announcement board. Both are useful reference links, not omissions from the municipal board capture.

## Planning / normal project output

The municipality publishes a dedicated [Urbanisme page](https://ajcostitx.net/ca/urbanisme) linking current and historical planning instruments, including the **NNSS vigent** and the **revisió/adaptació al Pla Territorial de Mallorca**. Its [NNSS Vigent archive](https://ajcostitx.net/ca/arxius-i-documents/nnss-vigent) provides the municipal documents. The official [BOIB publication of the revised/adapted NNSS](https://www.caib.es/eboibfront/pdf/ca/2017/21/971123) is dated `2017-02-18` (BOIB issue 21). The Govern's [MUIB municipal record for Costitx](https://muib.caib.es/mapurbibfront/normativa.jsp?identitat=290840) is publicly readable and corroborates the municipal planning coverage. Therefore `proyectos.enabled: true`; the adapter emits the verified NNSS instrument as normal project output, without inventing parcel coordinates or license records.

The Consell de Mallorca describes its [Arxiu d'Urbanisme](https://www.conselldemallorca.es/urbanisme) as its archive of approved planning instruments and points to a public visor. A direct request to the visor landing host returned HTTP 403 during review; the accessible MUIB and municipal documents are the verifiable alternatives used here. The MUIB is informational, so the municipal documents and BOIB remain the authoritative document links.

## Live evidence and validation

The live `municipio.anuncios_runner.update` run wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json` with `rows: 2`, `clicks: 0`, `complete: true`, and status `ok`. Source snapshots and the linked municipal notice and BOIB PDFs are retained in `evidence/` (`source_costitx_board.html`, `source_ajcostitx_anuncis.html`, `source_ajcostitx_tarifa_reduida.html`, `source_ajcostitx_tarifa_reduida.pdf`, `source_ajcostitx_urbanisme.html`, `source_muib_costitx_normativa.html`, and `source_costitx_nnss_boib_2017.pdf`).

Parser tests: `/home/pablo/homes/artifacts/municipio-local-batches-20261107/venv/bin/python -m unittest municipio.test_costitx` — 3 tests passed, including a non-urbanism notice and following a second archive page with deduplication.
