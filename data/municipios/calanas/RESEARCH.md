# Calañas: notice capture and municipal source review

## Official notice sources

- **Sede electrónica, Tablón de anuncios:** https://calanas.sedelectronica.es/board/ . This is the municipality's official Gestiona notice board. The linked municipal attention page also points visitors to the sede and describes its virtual notice board: https://www.calanas.es/es/ayuntamiento/atencion-ciudadana/ . The manifest enables announcements and fixes this official board URL; `municipio.gestiona_board.read_board` handles capture and pagination.
- **Board homepage:** https://calanas.sedelectronica.es/info.0 . It exposes the same board and currently lists recent notice summaries. The full board is linked as “Tablón de anuncios.”
- **Municipal “Publicaciones oficiales” section:** https://www.calanas.es/es/ayuntamiento/publicaciones-oficiales/ . Reviewed as an auxiliary municipal information section. It links to ordinance and employment pages, but does not expose a second structured notice board or a notice archive that mirrors the live board. It is not treated as an independent gazette.
- **Employment transparency record:** https://calanas.sedelectronica.es/transparency/46ca2279-6988-4e59-ba08-90856f5d628c/ . This is a thematic transparency collection, not a second board. Employment notices that appear on the board are included there without filtering.
- **Sede “Archivo” navigation:** the homepage's “Archivo” link resolves to https://calanas.sedelectronica.es/dossier.1, the public catalogue of procedures (including “Solicitud de Consulta de Fondos del Archivo”). It is not a historical notice archive. The live board exposes no archive control or earlier-page control; its full set of currently exposed notices was read.
- The Huelva provincial gazette is a separate general provincial publication. It is outside this municipal capture; documents mirrored on Calañas's own board are included through that board. The municipality also links a separate contractor profile, which is not the municipal notice board or a dedicated municipal notice archive.

## Live capture

Captured 2026-12-06 through `municipio.anuncios_runner.update` with the loaded manifest's `_output_dir` set to the supplied `evidence/` directory. Result: `status=ok`, 8 rows, 0 “Mostrar más” clicks, `truncated=false`; state records `complete=true`. The first-page board had 8 rows and no pagination control. There were no failed pages or loops. Evidence is preserved in `evidence/anuncios.jsonl` and `evidence/anuncios_state.json`.

All 8 source rows were retained, with original title, expediente, procedure, category, description, publication date, stable Gestiona document ID, and official document-preview URL. The source categories are 3 “Anuncios”, 4 “Ayudas y Subvenciones”, and 1 “Presupuesto”. Source publication dates range from 2025-02-13 through 2026-12-04; no end dates were shown. The reader retained all rows as pending classification. The board does not expose a separate attachment link in the row markup; each row's official preview-document URL is preserved.

## Planning feed

The official seat transparency page https://calanas.sedelectronica.es/transparency/af18cbe4-1a66-4c03-8ac3-848148f08d17/ exposes the dedicated “7.1.1 Plan General de Ordenación Urbanística” record and source documents. Calañas's web navigation links to this same PGOU record. This is a verified municipal planning source, so `proyectos.enabled=true`; `municipio/adapters/calanas.py` emits the PGOU as a separate planning record with the linked document-preview URLs, without inferring dates or geometry. The publication of the final PGOU in BOJA is independently verifiable at https://www.juntadeandalucia.es/boja/2026/214/49, but BOJA is not treated as an additional municipal notice board.

Licences and schedules remain disabled, and missing geocodes are not jittered. The notice capture was not blocked or truncated.
