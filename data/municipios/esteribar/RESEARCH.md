# Esteribar: official notice capture research

## Sources checked

- Municipal Gestiona notice board: https://esteribar.sedelectronica.es/board/ (primary source; shared Gestiona reader).
- Municipal electronic seat homepage and notices entry: https://esteribar.sedelectronica.es/ and https://esteribar.sedelectronica.es/info.0.
- Ayuntamiento website: https://www.esteribar.org/ (links to the electronic seat; no separate comprehensive notice archive was identified on the homepage).
- Municipal audiovisual/plenary archive: https://teledifusioncloud.net/esteribar/index.htm (official municipal archive, but it contains plenary recordings/minutes and is not the notice board or a dedicated notice archive).
- Eugi-branded seat checked at https://eugi.sedelectronica.es/board/; its separate title is “Sede Electrónica de Eugi” and the board confirms no notices. It is not treated as an Esteribar mirror.

The municipal seat is the official comprehensive board and the configured capture source. The board exposes current notices but no archive/history control or prior-issue list was visible on the checked page; the shared reader reports the exposed listing complete. The general Boletín Oficial de Navarra and independent procurement service are not included: they are separate provincial/procurement feeds. They may be useful for additional research, but are outside this municipal capture.

## Live capture

Captured through `municipio.anuncios_runner.update` with the manifest output directory set to the evidence directory. The shared reader visited the initial board page and required no “Mostrar más” requests (0 clicks). It returned 3 notices and `truncated=false` / state `complete=true`.

| Published | Original category | Procedure | Title |
|---|---|---|---|
| 2026-11-26 | Empleo Público | Selecciones de Personal y Provisiones de Puestos | RESOLUCIÓN Nº89 LISTADO DEFINITIVO ADMITIDAS Y EXCLUIDAS CONVOCATORIA OPOSICIÓN ADMINISTRATIVA |
| 2026-11-19 | Anuncios | Cierre y Liquidación del Presupuesto | Anuncio exposición pública cuentas 2025 |
| 2026-06-15 | Bandos | Procedimiento Genérico | BANDO PLAZO EXTRAORDINARIO DE MATRICULACION |

The reader preserved source URLs, titles, dates, expediente identifiers, categories, procedures, descriptions, and document IDs where supplied. The third-party Eugi-branded board returned a confirmed empty listing; no records were added from it. No access failures or pagination cap/loop occurred on the configured municipal board.

## Planning and other feeds

The inspected municipal homepage and seat did not provide a reliable planning feed or public licence register. Accordingly, `proyectos.enabled=false`, `licencias.enabled=false`, and `schedule.enabled=false`. This captures notices for all subjects on the municipal board, including planning notices if published there; it does not claim a separate planning inventory. The plenary archive is linked above as a useful research source, not merged into board announcements.
