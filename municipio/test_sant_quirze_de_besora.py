import json
import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.sant_quirze_de_besora import (
    BOARD_URL,
    ENS_ID,
    PAGE_SIZE,
    SantQuirzeDeBesoraAyuntamientoAdapter,
)


class _Response:
    def __init__(self, value):
        self.payload = value if isinstance(value, bytes) else json.dumps(value).encode("utf-8")

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def read(self):
        return self.payload


class SantQuirzeAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_preserves_non_urbanism_notice(self):
        seen_pages = []

        def fake_fetch(request, timeout=30):
            parsed = urlparse(request.full_url)
            if parsed.path.endswith("/edictes"):
                query = parse_qs(parsed.query)
                page = int(query["page"][0])
                seen_pages.append(page)
                body = json.loads(request.data)
                self.assertEqual(body["state"], "0")
                self.assertEqual(body["conceptes"], [])
                first = [{"id_edicte": str(n), "titol": f"Notice {n}",
                          "descripcio": "Test description", "data_publicacio": "2026-01-02",
                          "data_retirada": "2026-01-12", "tags": ["HISTORIC"],
                          "classificacions": [{"concepte": "Matèries", "categoria": "Govern"}]}
                         for n in range(1, PAGE_SIZE + 1)]
                second = [{"id_edicte": "26", "titol": "Convocatòria de personal",
                           "descripcio": "Procés selectiu municipal", "data_publicacio": "2026-02-03",
                           "data_retirada": "2026-02-23", "tags": ["ACTIU"],
                           "classificacions": [{"concepte": "Matèries", "categoria": "Personal"}]}]
                return _Response({"totalEdictes": 26, "edictes": first if page == 0 else second})
            if parsed.path.endswith("/evidencia"):
                return _Response(b'<Evidencia><Parametre nom="EXPEDIENT">Expedient 26</Parametre>'
                                 b'<Parametre nom="FITXER">acta.pdf</Parametre></Evidencia>')
            if "/edictes/" in parsed.path:
                number = parsed.path.rsplit("/", 1)[1]
                return _Response({"id_edicte": number, "classificacions": [
                    {"concepte": "Matèries", "categoria": "Personal", "subcategoria": "Selecció"}
                ], "documents": [], "adjunts": []})
            self.fail(f"Unexpected URL {request.full_url}")

        result = SantQuirzeDeBesoraAyuntamientoAdapter._read_anuncios(BOARD_URL, fetch=fake_fetch)
        self.assertEqual(seen_pages, [0, 1])
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 26)
        notice = result.anuncios[-1]
        self.assertEqual(notice["titulo"], "Convocatòria de personal")
        self.assertEqual(notice["categoria"], ["Personal"])
        self.assertEqual(notice["procedimiento"], ["Selecció"])
        self.assertEqual(notice["fecha_publicacion"], "2026-02-03")
        self.assertEqual(notice["expediente"], "Expedient 26")
        self.assertEqual(notice["archivo"], "acta.pdf")
        self.assertTrue(notice["url"].startswith("https://tauler.seu-e.cat/detall?"))

    def test_ids_are_stable_and_source_scoped(self):
        from municipio.adapters.sant_quirze_de_besora import _normalise_notice

        item = {"id_edicte": "123", "titol": "Avís", "classificacions": []}
        self.assertEqual(_normalise_notice(item)["id"], _normalise_notice(item)["id"])
        self.assertIn(ENS_ID, _normalise_notice(item)["url"])

    def test_verified_poum_parser_keeps_document_links_and_explicit_dates(self):
        from municipio.adapters.sant_quirze_de_besora import parse_plan_page

        html = """<h1>Pla d'Ordenació Urbanística Municipal (POUM)</h1>
        <p>Expedient: 2009 / 037690 / N</p>
        <p>Data aprovació: 15/06/2022</p><p>Data publicació: 29/07/2022</p>
        <a href="/media/repository/POUM/acord.pdf">Acord CTU</a>
        <a href="/media/repository/POUM/document.pdf">Document unitari</a>
        <a href="/media/repository/POUM/mobilitat.pdf">Avaluació mobilitat</a>
        <a href="/media/repository/POUM/memoria.pdf">Memòria</a>
        <a href="/media/repository/POUM/ambiental.pdf">Memòria ambiental</a></p>"""
        record = parse_plan_page(html)
        self.assertEqual(record["expediente"], "2009 / 037690 / N")
        self.assertEqual(record["fecha_aprob"], "2022-06-15")
        self.assertEqual(record["fecha_publicacion"], "2022-07-29")
        self.assertTrue(record["url_documento"].endswith("document.pdf"))
        self.assertEqual(len(record["documentos"]), 5)


if __name__ == "__main__":
    unittest.main()
