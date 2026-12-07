from __future__ import annotations

import json
import unittest

from municipio.adapters.atxondo import parse_notice_items, parse_publication_page, read_paginated_list


class AtxondoNoticeParserTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self) -> None:
        source = "https://egoitza.atxondo.eus/es-ES/Tablon/"
        rows = parse_notice_items(
            {
                "value": [
                    {
                        "Id": 73,
                        "Title": "Convocatoria de ayudas para asociaciones",
                        "EncodedAbsUrl": "https://egoitza.atxondo.eus/docs/ayudas.pdf",
                        "FechaPublicacion": "2026-03-14T09:00:00Z",
                        "Expediente": "SUB-2026-04",
                        "Categoria": "Subvenciones",
                        "Descripcion": "Bases municipales de ayudas.",
                        "Procedimiento": "Concurrencia competitiva",
                        "Created": "2025-01-01T00:00:00Z",
                    }
                ]
            },
            source,
        )

        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["id"], "atxondo-sp-73")
        self.assertEqual(row["titulo"], "Convocatoria de ayudas para asociaciones")
        self.assertEqual(row["url"], "https://egoitza.atxondo.eus/docs/ayudas.pdf")
        self.assertEqual(row["fecha_publicacion"], "2026-03-14")
        self.assertEqual(row["expediente"], "SUB-2026-04")
        self.assertEqual(row["categoria"], "Subvenciones")
        self.assertEqual(row["procedimiento"], "Concurrencia competitiva")
        # A CMS creation timestamp is not presented as the notice publication date.
        self.assertNotIn("Created", row)

    def test_reads_all_odata_pages_and_deduplicates(self) -> None:
        first = "https://example.test/announcements"
        second = "https://example.test/announcements?page=2"
        pages = {
            first: {"d": {"results": [{"Id": 1, "Title": "Notice one"}], "__next": second}},
            second: {"d": {"results": [
                    {"Id": 1, "Title": "Notice one duplicate"},
                    {"Id": 2, "Title": "Notice two"},
                ]}},
        }
        visited: list[str] = []

        def fetch(url: str) -> bytes:
            visited.append(url)
            return json.dumps(pages[url]).encode("utf-8")

        result = read_paginated_list(first, fetch=fetch)

        self.assertEqual(visited, [first, second])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["id"] for row in result.anuncios], ["atxondo-sp-1", "atxondo-sp-2"])

    def test_public_page_keeps_official_meeting_notice_and_iso_meeting_date(self) -> None:
        source = "https://www.atxondo.eus/es-ES/Ayuntamiento/Plenos_municipales/Paginas/2020.aspx"
        rows = parse_publication_page(
            source,
            '<a href="../Convocatorias%202020/pleno.pdf">Convocatoria 04-02-2020 (PDF 83KB)</a>',
            source_key="plenos",
            category="Convocatorias",
        )

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Convocatorias")
        self.assertEqual(rows[0]["fecha_reunion"], "2020-02-04")
        self.assertEqual(rows[0]["procedimiento"], "Convocatoria")
        self.assertTrue(rows[0]["url"].startswith("https://www.atxondo.eus/"))

    def test_page_failure_keeps_rows_and_marks_partial_result(self) -> None:
        first = "https://example.test/announcements"
        second = "https://example.test/announcements?page=2"

        def fetch(url: str) -> bytes:
            if url == first:
                return json.dumps(
                {"d": {"results": [{"Id": 1, "Title": "Notice one"}], "__next": second}}
                ).encode("utf-8")
            raise OSError("temporary failure")

        result = read_paginated_list(first, fetch=fetch)

        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
