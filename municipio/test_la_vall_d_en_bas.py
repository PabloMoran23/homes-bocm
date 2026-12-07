import unittest
from unittest.mock import patch

from municipio.adapters.la_vall_d_en_bas import _get_json, parse_evidence, parse_notice, read_board


class LaVallDenBasAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        summary = {
            "id_edicte": "1720760009_123", "titol": "Convocatòria de personal de brigada",
            "descripcio": "Convocatòria pública de personal", "data_publicacio": "03/04/2025",
            "data_retirada": "20/04/2025", "tags": ["ACTIU"],
        }
        detail = {**summary, "classificacions": [
            {"concepte": "Matèries", "categoria": "Recursos Humans", "subcategoria": "Dotació de personal"},
            {"concepte": "Tipus de Document", "categoria": "Publicació", "subcategoria": "Anunci"},
        ]}
        row = parse_notice(summary, detail, ["https://files.example/convocatoria.pdf"], {"expediente": "X2025000001"})
        self.assertEqual(row["id"], "etauler-1720760009-1720760009_123")
        self.assertEqual(row["fecha_publicacion"], "2025-04-03")
        self.assertEqual(row["categoria"], "Publicació / Anunci")
        self.assertEqual(row["procedimiento"], "Recursos Humans / Dotació de personal")
        self.assertEqual(row["expediente"], "X2025000001")

    def test_reads_all_pages_and_deduplicates(self):
        records = [
            {"id_edicte": "1720760009_1", "titol": "Ordre del dia del ple", "descripcio": "Ple", "data_publicacio": "2025-05-01"},
            {"id_edicte": "1720760009_2", "titol": "Subvencions per a entitats", "descripcio": "Ajuts", "data_publicacio": "2025-04-30"},
        ]
        pages = []

        def fake_get(url, *, params, timeout=30):
            if url.endswith("/edictes"):
                p = params["page"]
                pages.append(p)
                rows = [records[0]] if p == 0 else [records[1]] if p == 1 else []
                return {"totalEdictes": 2, "totalPages": 2, "edictes": rows}
            if "/evidencia" in url:
                return "<Evidencia><Parametre nom='EXPEDIENT'>X1</Parametre></Evidencia>"
            if url.endswith("/info"):
                return {"url": "https://files.example/notice.pdf"}
            return {**records[0 if url.endswith("_1") else 1], "classificacions": [], "documents": [], "adjunts": [], "referencies": []}

        with patch("municipio.adapters.la_vall_d_en_bas.time.sleep", lambda _: None):
            result = read_board("https://tauler.seu-e.cat/inici?idEns=1720760009", get_json=fake_get, delay_s=0)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(pages, [0, 1])
        self.assertEqual(result.anuncios[1]["titulo"], "Subvencions per a entitats")

    def test_signed_xml_evidence_survives_json_content_type(self):
        class Response:
            headers = {"content-type": "application/json"}
            text = '<Evidencia><Parametre nom="EXPEDIENT">X2026000001</Parametre><Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>'

            def raise_for_status(self):
                return None

            def json(self):
                raise ValueError("not JSON")

        with patch("municipio.adapters.la_vall_d_en_bas.requests.get", return_value=Response()):
            xml = _get_json("https://tauler.seu-e.cat/api/edictes/1/evidencia")
        self.assertEqual(parse_evidence(xml), {"expediente": "X2026000001", "archivo": "bases.pdf"})

    def test_plural_original_document_category_is_preserved(self):
        summary = {"id_edicte": "legacy-1", "titol": "Anunci", "classificacions": [
            {"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Edicte"},
        ]}
        row = parse_notice(summary)
        self.assertEqual(row["categoria"], "Publicació / Edicte")


if __name__ == "__main__":
    unittest.main()
