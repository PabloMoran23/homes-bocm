# Barruelo de Santullán: official notices and planning coverage

Research and live captures performed on 2026-12-06 using public, read-only HTTP access.

## Notice sources

| Source | URL | Finding |
| --- | --- | --- |
| Official municipal electronic seat, notice board | https://barruelodesantullan.sedelectronica.es/board/ | Public Gestiona board, read with the shared `municipio.gestiona_board.read_board` reader. |
| Official municipal Bandos list, hosted on the Diputación-supported municipal site | https://barruelodesantullan.es/ayuntamiento/documentacion-oficial/bandos/ | Dedicated official list with a linked public document; captured by the adapter. |
| Official Urbanismo announcement lists, same municipal site | https://barruelodesantullan.es/ayuntamiento/urbanismo/ | The municipality describes this as its announcements board for urban development. Its linked current, in-process, closed and land-use intervention lists were all visited and captured by the adapter. |
| Official municipal homepage | https://www.barruelo.com/ | Links to the electronic seat and “Bando Móvil”. It lists municipal news and civic information, not a separate formal gazette or notice archive. |
| Bando Móvil communication channel | https://www.bandomovil.com/web.php?municipio=barruelodesantullan | Linked from the municipal homepage. It is an informational app/web channel with news, events, and notices; it does not identify itself as the legal notice board or gazette, so it is documented as a useful link but not merged into formal notice capture. |

The official site also exposes a contractor profile at https://contrataciondelestado.es/wps/poc?uri=deeplink%3AperfilContratante&ubicacionOrganica=Bc1L9EvR8IQ%3D. It is a separate procurement service and outside this municipal-board capture. The general Boletín Oficial de la Provincia de Palencia is not a dedicated Barruelo board or issue archive, so it is not included. Both may be useful for separate research.

## Live notice capture

The capture used `municipio.anuncios_runner.update` with the loaded manifest’s `_output_dir` set to the supplied `evidence/` directory. The call returned `status=ok`, `rows=2`, `clicks=0`, `truncated=false`; `anuncios_state.json` records `complete=true`. Six public list pages were visited: the Gestiona board; the Bandos list; and all four Urbanismo list URLs below. The Gestiona board exposed one page and no further-page button; the other pages exposed no pagination controls.

- https://barruelodesantullan.sedelectronica.es/board/
- https://barruelodesantullan.es/ayuntamiento/documentacion-oficial/bandos/
- https://barruelodesantullan.es/ayuntamiento/urbanismo/?g=10&st=0
- https://barruelodesantullan.es/ayuntamiento/urbanismo/?g=10&st=1
- https://barruelodesantullan.es/ayuntamiento/urbanismo/?g=10&st=2
- https://barruelodesantullan.es/ayuntamiento/urbanismo/?g=20

Captured notices and source metadata:

1. `BONIFICACIONES 2026` — Gestiona document https://barruelodesantullan.sedelectronica.es/preview-document/b03df863-cdc4-4c28-8234-9ba6e61db58c. Publication date `2026-12-01`; expediente `301/2019`; original procedure `Procedimiento Genérico`; original category `Bandos`; description `Bando bonificaciones`; ID `gestiona-12a6628108a116a4167f`. No separate attachment link was exposed in the board row.
2. `Bando Barruelo de Santullán` — official Bandos entry and attachment https://barruelodesantullan.es/index.php/download/11994/?tmstv=1796580231; source list https://barruelodesantullan.es/ayuntamiento/documentacion-oficial/bandos/; original category `Bandos`; ID `barruelo-c74b14856e872e251bee`. The list gives no publication date, expediente, procedure, or description, so those fields are left empty.

Urbanismo list pages returned successfully and each reported no current content. There was no access failure, cap, or partial page on the notice capture. These official list endpoints will be revisited by the adapter on each update.

Evidence retained in the job evidence directory: `board.html`, `bandos.html`, `urbanismo.html`, `urbanismo_0.html` through `urbanismo_3.html`, `municipal-home.html`, `bandomovil.html`, runner outputs `anuncios.jsonl` and `anuncios_state.json`, and the empty first `proyectos.jsonl` output. Source URLs are preserved in the captured rows.

## Planning and other feeds

The official Urbanismo page is a structured municipal planning feed with sections for informational documents, planning in public review, closed proceedings, approved plans, and licences/other land-use acts. The municipal pages `?g=10&st=0`, `?g=10&st=1`, and `?g=10&st=2` all currently state “No hay contenido de este tipo”; hence the live project capture has zero rows, but the verified feed remains enabled for future records. The official page also links approved plans to the Junta de Castilla y León municipal plan listing: http://servicios.jcyl.es/PlanPublica/lplanes.plau?municipio=3402780001701%20. A direct public read of that endpoint was refused by connection reset, and the web reader could not open it; the accessible municipal Urbanismo lists remain configured as the reliable planning feed. This regional link is recorded as a useful alternative, not misreported as captured.

The Urbanismo page's land-use/licence list currently reports no content. No separate public register of granted building or activity licences was verified, so `licencias.enabled` is `false`. No schedule capture is configured.
