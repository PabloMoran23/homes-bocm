import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.el_montmell import BOARD_URL, ENS_ID, TRANSPARENCY_ARCHIVE_URL, parse_transparency_archive, read_board


def notice(notice_id, title, *, category="Població"):
    return {
        "id_edicte": str(notice_id),
        "titol": title,
        "descripcio": title + " descripció",
        "data_publicacio": "2026-02-03",
        "data_retirada": "2026-02-20",
        "tags": ["ACTIU"],
        "classificacions": [
            {"concepte": "Matèries", "categoria": category, "subcategoria": None, "tipus": 2},
            {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Serveis", "tipus": 3},
            {"concepte": "Tipus de documents", "categoria": "Publicació", "subcategoria": "Anunci", "tipus": 1},
        ],
    }


class FakeResponse:
    def __init__(self, value=None, text=""):
        self.value = value
        self.text = text

    def raise_for_status(self):
        pass

    def json(self):
        return self.value


class FakeSession:
    def __init__(self, pages, details):
        self.pages = pages
        self.details = details
        self.visited_pages = []

    def get(self, url, **kwargs):
        parsed = urlparse(url)
        if url == TRANSPARENCY_ARCHIVE_URL:
            return FakeResponse(text="<html><body>No archive entries.</body></html>")
        if parsed.path.endswith("/edictes"):
            page = int(parse_qs(parsed.query)["page"][0])
            self.visited_pages.append(page)
            return FakeResponse(self.pages[page])
        notice_id = parsed.path.rsplit("/", 1)[-1]
        return FakeResponse(self.details.get(notice_id, {}))


class ElMontmellBoardTests(unittest.TestCase):
    def test_transparency_archive_keeps_attachment_without_inventing_date(self):
        rows = parse_transparency_archive(
            '<a href="/documents/613357/11221322/Anunci.pdf/0a6ef552-b3a8-459a-b4c2-23c70edff201">'
            'Descarrega Anunci aprovacio incial ordenança</a>'
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Descarrega Anunci aprovacio incial ordenança")
        self.assertNotIn("fecha_publicacion", rows[0])
        self.assertTrue(rows[0]["documentos"][0]["url"].startswith("https://seu-e.cat/documents/"))

    def test_includes_non_urbanism_notice_and_original_metadata(self):
        item = notice("11", "Padró de l'escola bressol", category="Ensenyament")
        session = FakeSession(
            [{"totalEdictes": 1, "totalPages": 1, "edictes": [item]}],
            {"11": {"referencias": [], "documents": [{"uuidEdicte": "abc-123"}], "adjunts": []}},
        )

        result = read_board(BOARD_URL, session=session, page_size=25)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        captured = result.anuncios[0]
        self.assertEqual(captured["titulo"], "Padró de l'escola bressol")
        self.assertEqual(captured["categoria"][0]["categoria"], "Ensenyament")
        self.assertEqual(captured["procedimiento"][0]["subcategoria"], "Serveis")
        self.assertEqual(captured["fecha_publicacion"], "2026-02-03")
        self.assertEqual(captured["documentos"][0]["id"], "abc-123")
        self.assertEqual(captured["id"], f"etauler-{ENS_ID}-11")

    def test_reads_all_pages_and_deduplicates_notices(self):
        first = notice("21", "Contractació menor")
        second = notice("22", "Aprovació inicial d'ordenança")
        session = FakeSession(
            [
                {"totalEdictes": 3, "totalPages": 2, "edictes": [first, second]},
                {"totalEdictes": 3, "totalPages": 2, "edictes": [second, notice("23", "Edicte de padró")]},
            ],
            {},
        )

        result = read_board(BOARD_URL, session=session, page_size=2)

        self.assertEqual(session.visited_pages, [0, 1])
        self.assertEqual(result.clicks, 3)  # two API pages plus the transparency archive page
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"21", "22", "23"})


if __name__ == "__main__":
    unittest.main()
