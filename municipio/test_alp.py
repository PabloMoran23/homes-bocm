import unittest
from unittest.mock import patch

from municipio.adapters.alp import (
    AlpAyuntamientoAdapter,
    EDICTES_URL,
    ENS_ID,
    _parse_bop_page,
)


class _Response:
    def __init__(self, value=None, *, url="https://tauler.seu-e.cat/inici?idEns=1700620002", content=None):
        self.value = value
        self.url = url
        self.content = content or b""

    def raise_for_status(self):
        return None

    def json(self):
        return self.value


class _PagedSession:
    def __init__(self):
        self.page_calls = []

    def get(self, url, **kwargs):
        if "/evidencia" in url:
            return _Response(content=b'<Evidencia><Parametre nom="EXPEDIENT">X2026/1</Parametre><Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>')
        if "/api/edictes/" in url:
            edicte = url.rsplit("/", 1)[-1]
            return _Response({
                "classificacions": [{"categoria": "Recursos Humans", "subcategoria": "Selecció"}],
                "documents": [{"uuidEdicte": "uuid-" + edicte}], "adjunts": [], "referencies": [],
            })
        if "/api/documents/" in url:
            return _Response({"url": "https://tauler.seu-e.cat/document.pdf"})
        return _Response(url=url)

    def post(self, url, *, params, json, **kwargs):
        self.page_calls.append((params["page"], json))
        page = params["page"]
        item = {
            "id_edicte": f"{ENS_ID}_{page + 1}",
            "titol": "Convocatòria de plaça d’administratiu" if page == 0 else "Aprovació d’ordenança",
            "descripcio": "Anunci municipal", "tags": ["HISTORIC"],
            "data_publicacio": "2026-01-03", "data_retirada": "2026-01-10",
        }
        return _Response({"totalEdictes": 2, "totalPages": 2, "edictes": [item]})


class AlpAnnouncementTests(unittest.TestCase):
    def test_reads_all_pages_and_non_urbanism_notice_without_filtering(self):
        adapter = AlpAyuntamientoAdapter("alp", {})
        session = _PagedSession()
        with patch("municipio.adapters.alp.requests.Session", return_value=session):
            rows, pages, truncated = adapter._read_etauler(
                "https://tauler.seu-e.cat/inici?idEns=1700620002", session,
            )
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual([call[0] for call in session.page_calls], [0, 1])
        self.assertTrue(all(call[1]["state"] == "0" and call[1]["conceptes"] == [] for call in session.page_calls))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["titulo"], "Convocatòria de plaça d’administratiu")
        self.assertEqual(rows[0]["categoria"], "Recursos Humans")
        self.assertEqual(rows[0]["expediente"], "X2026/1")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-01-03")
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://tauler.seu-e.cat/document.pdf")

    def test_bop_mirror_parser_preserves_official_pdf_and_does_not_infer_dates(self):
        html = '''<article><a href="https://ssl4.ddgi.cat/bopV1/pdf/2026/224/202622409910.pdf">AJUNTAMENT D'ALP - Aprovació de bases</a></article>
        <p><a href="https://alp2500.cat/media/sites/94/EDICTE-DIA-23-10-2017.pdf">EDICTE DIA 23/10/2017</a></p>'''
        rows = _parse_bop_page(html, EDICTES_URL)
        self.assertEqual(len(rows), 2)
        bop = next(row for row in rows if row["url"].startswith("https://ssl4.ddgi.cat/"))
        archive = next(row for row in rows if row["url"].startswith("https://alp2500.cat/"))
        self.assertEqual(bop["url"], "https://ssl4.ddgi.cat/bopV1/pdf/2026/224/202622409910.pdf")
        self.assertIsNone(bop["fecha_publicacion"])
        self.assertIsNone(bop["expediente"])
        self.assertEqual(archive["titulo"], "EDICTE DIA 23/10/2017")


if __name__ == "__main__":
    unittest.main()
