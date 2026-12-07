import unittest
from unittest.mock import patch

from municipio.adapters.forallac import ForallacAyuntamientoAdapter, parse_board_page


def row(doc_id, title, category, published, expediente="EXP/1"):
    return f'''<tr><td class="class_name"><a href="https://forallac.eadministracio.cat/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">{expediente}</td><td class="class_folderName">Procediment genèric</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripció de {title}</td>
    <td class="class_dateFrom">{published}</td></tr>'''


def ajax_for(fragment):
    return ('<?xml version="1.0"?><ajax-response><component id="newrow"><![CDATA['
            + fragment + ']]></component><component id="pager"><![CDATA['
            + '<div id="pager" style="display:none"></div>'
            + ']]></component></ajax-response>')


class FakeResponse:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return FakeResponse(next(self.responses))


class ForallacAdapterTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_original_fields(self):
        page = '<table class="AdvertisementBoardListPanel"><tbody>' + row(
            "doc-nonurban", "Lista de candidatos a jurado", "Anuncis", "30/01/2025", "140/2025"
        ) + '</tbody></table>'
        parsed = parse_board_page(page)
        self.assertEqual(len(parsed), 1)
        notice = parsed[0]
        self.assertEqual(notice["titulo"], "Lista de candidatos a jurado")
        self.assertEqual(notice["categoria"], "Anuncis")
        self.assertEqual(notice["procedimiento"], "Procediment genèric")
        self.assertEqual(notice["expediente"], "140/2025")
        self.assertEqual(notice["fecha_publicacion"], "2025-01-30")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reads_all_wicket_pages_until_hidden_pager(self):
        first = '''<table class="AdvertisementBoardListPanel"><tbody>''' + row(
            "urban-1", "Aprobación inicial del plan", "Planejament", "19/11/2026"
        ) + row("notice-1", "Convocatoria de empleo", "Anuncis", "18/11/2026") + '''
        </tbody></table><div class="more_results"><button onclick="wicketAjaxGet('?next=2')">Veure'n més</button></div>'''
        later = ajax_for(row("notice-2", "Llista de candidats", "Anuncis", "30/01/2025"))
        detail = '<div id="validationPageInfoDocument"><a href="/file.pdf">PDF</a></div>'
        session = FakeSession([first, later, detail, detail, detail])
        adapter = ForallacAyuntamientoAdapter("forallac", {"request_delay_s": 0}, "https://forallac.cat")
        adapter._session = session
        with patch("municipio.adapters.forallac.time.sleep"):
            result = adapter.read_anuncios("https://forallac.eadministracio.cat/board")
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 3)
        self.assertIn("Convocatoria de empleo", [r["titulo"] for r in result.anuncios])
        self.assertTrue(session.calls[1][1]["headers"]["Wicket-Ajax"] == "true")
        self.assertTrue(all(r["adjuntos"][0]["url"].endswith("/file.pdf") for r in result.anuncios))


if __name__ == "__main__":
    unittest.main()
