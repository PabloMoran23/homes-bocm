# Montejícar: notice board and municipal feeds

## Official sources checked

- **Official electronic notice board (captured):** [https://montejicar.sedelectronica.es/board/](https://montejicar.sedelectronica.es/board/). The Ayuntamiento's official website links to this sede as its electronic headquarters. It is an `espublico Gestiona` board, so capture uses `municipio.gestiona_board.read_board` through the shared `anuncios_runner` path. The row links open the official document preview pages, which expose “Descargar una copia”.
- **Official headquarters home:** [https://montejicar.sedelectronica.es/info.0](https://montejicar.sedelectronica.es/info.0), which links to the notice board and the transparency portal.
- **Official transparency portal:** [https://montejicar.sedelectronica.es/transparency](https://montejicar.sedelectronica.es/transparency). It is a categorized document repository (including employment and urbanism documents), not a dated archive of board exposures, so it is not treated as a second notice list.
- **Official municipal website:** [https://www.montejicar.es/](https://www.montejicar.es/), with a general [Noticias y Eventos](https://www.montejicar.es/noticias-y-eventos/) archive and an [Urbanismo](https://www.montejicar.es/urbanismo/) information page. The news archive contains municipal news and some notice-like posts, but it is not designated as an official notice board or a dedicated mirror of the board. The urbanism page is informational and links to sede procedures; it does not expose a dependable planning/project register.
- The general [Boletín Oficial de la Provincia de Granada](https://bop.dipgra.es/) and the separate contractor profile are useful official publication links, but are outside this municipal-board capture scope. The BOP is a province-wide gazette, not a Montejícar-specific issue archive.

## Capture performed

On 2026-12-06, `municipio.anuncios_runner.update` was run with the Montejícar manifest and `manifest._output_dir` set to the requested `evidence/` directory. The source response was HTTP 200 and saved as `evidence/montejicar-board-source.html`; the runner wrote `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

| Source | Pages requested | Notices | Publication dates | Metadata exposed |
| --- | ---: | ---: | --- | --- |
| Official Gestiona `/board/` | 1 initial page, 0 “Mostrar más” clicks | 2 | 2026-10-08; 2025-01-20 | Both rows include title, expediente, procedure, original category, description, publication date, stable Gestiona document ID, and official preview/document URL. |

The two captured records are **ANUNCIO BASES BOP** (expediente 187/2026; procedure “Selecciones de Personal y Provisiones de Puestos”; category “Empleo Público”) and **LISTA DEFINITIVA DE CANDIDATOS A JURADO** (expediente 133/2024; “Procedimiento Genérico”; category “Anuncios”). No end date is shown. Their official preview pages provide the copy/download action; the preview URL is retained as the record URL.

The live reader returned `status=ok`, `rows=2`, `clicks=0`, `truncated=false`; state records `complete=true`. The board displayed both entries and no pagination control, so all currently exposed rows were read. The live board does not offer a public past-exposure archive. No inaccessible official board or dedicated municipal mirror was found. Older notices no longer exposed on this live board are therefore not asserted as captured.

Parser tests exercise a non-urbanism employment notice and a two-page response ending through the Gestiona pager's terminal response. Tests are deterministic and require no network.

## Planning and other outputs

No reliable public feed/inventory of planning instruments or projects was verified. The official Urbanismo page is informational, while the sede transparency category is a general document repository and has no dependable active-project publication dates/status. Accordingly, `proyectos.enabled: false`. Licences and schedule are disabled, and missing-coordinate jitter is false. No dates or coordinates have been inferred.
