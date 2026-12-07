"""Deterministic tests for the e-Tauler archive reader."""
import unittest
from unittest.mock import patch

from municipio.adapters.les_masies_de_voltrega import (
    BOARD_URL,
    ENS_ID,
    LesMasiesDeVoltregaAdapter,
    parse_municipal_archive_page,
    parse_municipal_rss_page,
    parse_notice,
)


def response(payload):
    class FakeResponse:
        def raise_for_status(self):
            return None

        def json(self):
            return payload

    return FakeResponse()


class ParseNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_subject_and_date(self):
        row = parse_notice(
            {
                "id_edicte": "987",
                "titol": "Convocatòria de plaça d'administratiu",
                "descripcio": "Bases de la selecció de personal",
                "data_publicacio": "2026-11-12",
                "data_retirada": "2026-12-02",
                "tags": ["HISTORIC"],
                "classificacions": [{"concepte": "Matèries", "categoria": "Recursos humans"}],
            },
            {"classificacions": [{"concepte": "Matèries", "categoria": "Recursos humans"}]},
        )
        self.assertEqual(row["id"], f"etauler-{ENS_ID}-987")
        self.assertEqual(row["categoria"], ["Recursos humans"])
        self.assertEqual(row["fecha_publicacion"], "2026-11-12")
        self.assertEqual(row["fecha_fin"], "2026-12-02")
        self.assertIn("Convocatòria", row["titulo"])
        self.assertTrue(row["url"].startswith("https://"))

    def test_detail_dates_and_document_metadata_are_normalized(self):
        row = parse_notice(
            {"id_edicte": "88", "data_publicacio": "2026-02-01"},
            {"titol": "Avís", "data_publicacio": "01/02/2026",
             "documents": [{"uuidEdicte": "doc-uuid"}]},
            [{"id": "doc-uuid", "url": "https://files.example.org/a.pdf",
              "metadata_url": "https://tauler.seu-e.cat/api/documents/doc-uuid/info?ens=811730008"}],
        )
        self.assertEqual(row["fecha_publicacion"], "2026-02-01")
        self.assertEqual(row["documentos"][0]["url"], "https://files.example.org/a.pdf")
        self.assertEqual(row["documentos"][0]["id"], "doc-uuid")


class PaginationTests(unittest.TestCase):
    def test_reads_all_pages_and_deduplicates_without_subject_filter(self):
        summaries = {
            0: [{"id_edicte": "1", "titol": "Acord de ple", "data_publicacio": "2026-04-02",
                 "classificacions": [{"categoria": "Govern"}]}],
            1: [{"id_edicte": "1", "titol": "Acord de ple", "data_publicacio": "2026-04-02"},
                {"id_edicte": "2", "titol": "Oferta de treball", "data_publicacio": "2026-03-01",
                 "classificacions": [{"categoria": "Recursos humans"}]}],
        }
        listing_calls = []

        def post(url, *, params, json, headers, timeout):
            listing_calls.append((params["page"], json.copy()))
            page = params["page"]
            return response({"totalEdictes": 2, "edictes": summaries.get(page, [])})

        def get(url, *, params, headers, timeout):
            notice_id = url.rsplit("/", 1)[-1]
            title = {record["id_edicte"]: record["titol"]
                     for records in summaries.values() for record in records}[notice_id]
            return response({"id_edicte": notice_id, "titol": title,
                             "classificacions": [], "documents": [], "adjunts": []})

        adapter = LesMasiesDeVoltregaAdapter("les-masies-de-voltrega")
        with patch("municipio.adapters.les_masies_de_voltrega.requests.post", side_effect=post), \
             patch("municipio.adapters.les_masies_de_voltrega.requests.get", side_effect=get), \
             patch.object(adapter, "_read_municipal_archives", return_value=([], [], [], [], [], 0)):
            result = adapter.read_anuncios(BOARD_URL)

        self.assertEqual([page for page, _ in listing_calls], [0, 1])
        self.assertTrue(all(filters == {"conceptes": [], "cerca": "", "destacat": False, "state": "0"}
                            for _, filters in listing_calls))
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"1", "2"})
        self.assertTrue(any("Oferta de treball" in row["titulo"] for row in result.anuncios))

    def test_failed_detail_marks_union_truncated_and_keeps_summary(self):
        def post(url, *, params, json, headers, timeout):
            return response({"totalEdictes": 1,
                             "edictes": [{"id_edicte": "5", "titol": "Edicte municipal"}]})

        def get(*args, **kwargs):
            raise OSError("temporary failure")

        adapter = LesMasiesDeVoltregaAdapter("les-masies-de-voltrega")
        with patch("municipio.adapters.les_masies_de_voltrega.requests.post", side_effect=post), \
             patch("municipio.adapters.les_masies_de_voltrega.requests.get", side_effect=get), \
             patch.object(adapter, "_read_municipal_archives", return_value=([], [], [], [], [], 0)):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["documento_id"], "5")

    def test_municipal_issue_archive_discovers_paginated_pages(self):
        first = '''<ul class="articlelist"><li><a href="/actualitat/butlleti-municipal/issue-190.html">Butlletí nº 190</a></li></ul>
                   <a href="/actualitat/butlleti-municipal?pag=2&amp;lang=ca">2</a>
                   <a href="/actualitat/butlleti-municipal?pag=2">2</a>'''
        entries, pages = parse_municipal_archive_page(first, "https://www.lesmasiesdevoltrega.cat/actualitat/butlleti-municipal")
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["titulo"], "Butlletí nº 190")
        self.assertEqual(pages, ["https://www.lesmasiesdevoltrega.cat/actualitat/butlleti-municipal?pag=2"])

    def test_publication_rss_preserves_iso_date_and_declared_archive_length(self):
        xml = '''<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom"><channel>
          <title>Publicacions</title>
          <atom:link rel="last" href="https://www.lesmasiesdevoltrega.cat/rss/14?page=2" />
          <item><title>Butlletí nº 190</title><link>https://www.lesmasiesdevoltrega.cat/actualitat/butlleti-municipal/issue-190.html</link>
            <pubDate>Wed, 04 Nov 2026 09:07:08 +0100</pubDate></item>
        </channel></rss>'''
        entries, last_page = parse_municipal_rss_page(
            xml, "https://www.lesmasiesdevoltrega.cat/rss/14?page=1", "butlleti")
        self.assertEqual(last_page, 2)
        self.assertEqual(entries[0]["fecha_publicacion"], "2026-11-04")


if __name__ == "__main__":
    unittest.main()
