import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.cabra_del_camp import API, ARCHIVE_PAGES, BOARD, CabraDelCampAyuntamientoAdapter


class CabraDelCampAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = CabraDelCampAyuntamientoAdapter("cabra-del-camp")

    def test_reads_all_pages_and_deduplicates_by_official_notice_id(self):
        pages = {
            0: {"totalEdictes": 2, "totalPages": 2, "edictes": [
                {"id_edicte": "100", "titol": "Bando", "data_publicacio": "02/12/2026"},
            ]},
            1: {"totalEdictes": 2, "totalPages": 2, "edictes": [
                {"id_edicte": "101", "titol": "Convocatoria de empleo", "data_publicacio": "01/12/2026"},
                {"id_edicte": "100", "titol": "Bando duplicado"},
            ]},
        }

        def fake_json(url):
            parsed = urlparse(url)
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query)["page"][0])
                return pages[page]
            notice_id = parsed.path.rsplit("/", 1)[-1]
            return {
                "id_edicte": notice_id,
                "titol": pages[0]["edictes"][0]["titol"] if notice_id == "100" else "Convocatoria de empleo",
                "descripcio": "Bases de la convocatoria" if notice_id == "101" else "Aviso municipal",
                "data_publicacio": "02/12/2026" if notice_id == "100" else "01/12/2026",
                "data_retirada": "12/12/2026",
                "classificacions": [{"concepte": "Matèries", "categoria": "Personal", "subcategoria": "Selecció"}] if notice_id == "101" else [],
                "documents": [], "adjunts": [], "referencias": [],
            }

        result = self.adapter.read_anuncios(BOARD, json_get=fake_json, html_get=lambda url: "")
        self.assertEqual(result.clicks, 4)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"100", "101"})
        self.assertEqual(len(result.anuncios), 2)

    def test_keeps_non_urbanism_notice_and_original_procedure(self):
        summary = {"id_edicte": "984", "titol": "Convocatòria de personal", "data_publicacio": "2026-11-03"}
        detail = {
            "titol": summary["titol"], "descripcio": "Expedient: RH/2026/4. Presentació de sol·licituds.",
            "data_publicacio": "03/11/2026", "data_retirada": None,
            "classificacions": [{"categoria": "Personal", "subcategoria": "Selecció de personal"}],
            "documents": [], "adjunts": [], "referencias": [],
        }
        row = self.adapter._record("984", summary, detail, lambda url: {})
        self.assertEqual(row["categoria_original"], "Personal")
        self.assertEqual(row["procedimiento"], "Selecció de personal")
        self.assertEqual(row["fecha_publicacion"], "2026-11-03")
        self.assertEqual(row["expediente"], "RH/2026/4")
        self.assertIsNone(row["fecha_fin"])

    def test_document_attachments_are_retained(self):
        detail = {
            "titol": "Anunci", "descripcio": "", "classificacions": [], "documents": [
                {"uuidEdicte": "abc"},
            ], "adjunts": [], "referencias": [],
        }
        row = self.adapter._record("55", {}, detail, lambda url: {"url": "https://files.example.org/doc.pdf"})
        self.assertEqual(row["adjuntos"], ["https://files.example.org/doc.pdf"])
        self.assertTrue(row["url"].startswith("https://"))

    def test_page_failure_keeps_rows_but_marks_capture_truncated(self):
        def fake_json(url):
            if url.startswith(f"{API}/edictes?"):
                page = int(parse_qs(urlparse(url).query)["page"][0])
                if page == 0:
                    return {"totalEdictes": 2, "totalPages": 2, "edictes": [{"id_edicte": "1", "titol": "Avis"}]}
                raise OSError("temporary page error")
            return {"titol": "Avis", "descripcio": "", "classificacions": [], "documents": [], "adjunts": [], "referencias": []}

        result = self.adapter.read_anuncios(BOARD, json_get=fake_json, html_get=lambda url: "")
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)

    def test_legacy_archive_keeps_documents_as_public_notices(self):
        html = """
        <div class='field-name-body'>
          <p>Edicte aprovació inicial pressupost municipal</p>
          <p>Text de l'anunci amb acord plenari.</p>
          <p><a href='/sites/cabradelcamp/files/edicte_pressupost.pdf'>Prem AQUÍ</a></p>
          <p><a href='/edicte-delegacio-competencies'>Edicte delegació competències</a></p>
        </div>
        """
        rows, visited, truncated = self.adapter._read_legacy_archives(
            lambda url: html if url in ARCHIVE_PAGES else "<html></html>"
        )
        self.assertEqual(visited, 3)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], None)
        self.assertTrue(rows[0]["url"].startswith("https://cabra.altanet.org/"))


if __name__ == "__main__":
    unittest.main()
