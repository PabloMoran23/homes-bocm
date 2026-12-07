import json
import unittest

from municipio.adapters.sentmenat import fetch_archive_records, parse_archive_record, parse_planning_index
from municipio.gestiona_board import read_board


def _gestiona_row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://sentmenat.eadministracio.cat/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procediment</td>
    <td class="class_boardCategory">Categoria original</td><td class="class_description">Descripció</td>
    <td class="class_dateFrom">07/12/2026</td></tr>'''


class _Response:
    def __init__(self, value):
        self.value = value
        self.content = json.dumps(value, ensure_ascii=False).encode()

    def raise_for_status(self):
        pass

    def json(self):
        return self.value


class _ArchiveSession:
    def __init__(self):
        self.pages = []

    def post(self, url, json, headers, timeout):
        page = int(url.split("page=")[1].split("&", 1)[0])
        self.pages.append(page)
        record = {
            "id_edicte": str(700 + page),
            "titol": "Oferta pública de treball: auxiliar administratiu" if page == 0 else "Aprovació inicial del POUM",
            "descripcio": "Bases i convocatòria del procés selectiu" if page == 0 else "Exposició pública",
            "data_publicacio": "01/12/2021", "data_retirada": "15/12/2021", "tags": ["HISTORIC"],
        }
        return _Response({"totalEdictes": 2, "edictes": [record]})

    def get(self, url, headers, timeout):
        return _Response({"classificacions": [{"concepte": "Matèries", "categoria": "RECURSOS HUMANS I PERSONAL"}],
                          "documents": [], "adjunts": [], "referencies": []})


class SentmenatAdapterTests(unittest.TestCase):
    def test_archive_keeps_non_urbanism_notice_and_original_category(self):
        record = {
            "id_edicte": "700", "titol": "Oferta pública de treball: auxiliar administratiu",
            "descripcio": "Bases i convocatòria del procés selectiu", "data_publicacio": "01/12/2021",
            "data_retirada": "15/12/2021", "tags": ["HISTORIC"],
        }
        row = parse_archive_record(record, {"classificacions": [
            {"concepte": "Matèries", "categoria": "RECURSOS HUMANS I PERSONAL", "subcategoria": None, "tipus": 2}
        ]})
        self.assertIn("Oferta pública", row["titulo"])
        self.assertEqual(row["fecha_publicacion"], "2021-12-01")
        self.assertEqual(row["fecha_fin"], "2021-12-15")
        self.assertEqual(row["categoria"][0]["categoria"], "RECURSOS HUMANS I PERSONAL")
        self.assertTrue(row["url"].startswith("https://"))

    def test_archive_walks_every_page(self):
        session = _ArchiveSession()
        rows, pages, truncated = fetch_archive_records(session=session, page_size=1)
        self.assertEqual(session.pages, [0, 1])
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)

    def test_shared_gestiona_reader_paginates(self):
        first = '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'?next=1\')">more</button></div>' + _gestiona_row("00000000-0000-0000-0000-000000000001", "Convocatòria laboral")
        second = _gestiona_row("00000000-0000-0000-0000-000000000002", "Anunci d'obres")
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board("https://sentmenat.eadministracio.cat/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_planning_index_extracts_publication_dates(self):
        html = '''<table class="adjunts"><tr><th>Data</th><th>Butlletí</th><th>Núm.</th><th>Descripció</th><th>Més informació</th></tr>
        <tr><td>12/03/2026</td><td>DOGC</td><td>9623</td><td>Aprovació definitiva de modificació del Pla general de Sentmenat</td><td></td><td></td></tr></table>'''
        row = parse_planning_index(html)[0]
        self.assertEqual(row["fecha_publicacion"], "2026-03-12")
        self.assertIn("Sentmenat", row["titulo"])


if __name__ == "__main__":
    unittest.main()
