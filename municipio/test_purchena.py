import unittest
from municipio.adapters.purchena import ARCHIVE, BOARD, PurchenaAyuntamientoAdapter, parse_view


def _view(rows="", next_url=None):
    next_link = f'<a href="{next_url}">Next</a>' if next_url else ""
    return f'''<html><table class="domino-view">{rows}</table>{next_link}</html>'''


def _record(title, unid):
    return f'''<tr class="domino-viewentry"><td><a href="/Servicios/Tablon/Tablon.nsf/91ce5e2bd0967392c1256a0e003d1007/{unid}?OpenDocument">{title}</a></td></tr>'''


class _Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class PurchenaParserTests(unittest.TestCase):
    def test_expanded_view_extracts_nonurbanism_notice_and_original_category(self):
        page = _view(
            '<tr class="domino-viewentry"><td colspan="5"><b>Empleo Público</b></td></tr>'
            + _record("Convocatoria de empleo administrativo", "a" * 32)
        )
        records, next_url = parse_view(page)
        self.assertIsNone(next_url)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo administrativo")
        self.assertEqual(records[0]["categoria"], "Empleo Público")
        self.assertTrue(records[0]["url"].startswith("https://"))

    def test_live_reader_collects_multiple_pages_and_details(self):
        next_page = BOARD + "&Start=1.1.1"
        detail_prefix = "https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/91ce5e2bd0967392c1256a0e003d1007/"
        detail1 = detail_prefix + "a" * 32 + "?OpenDocument"
        detail2 = detail_prefix + "b" * 32 + "?OpenDocument"
        pages = {
            BOARD: _view('<tr class="domino-viewentry"><td colspan="5"><b>Empleo Público</b></td></tr>' + _record("Convocatoria de empleo", "a" * 32), next_page),
            next_page: _view(
                '<tr class="domino-viewentry"><td colspan="5"><b>Normas</b></td></tr>'
                '<tr class="domino-viewentry"><td colspan="4"><b>Ordenanzas</b></td></tr>'
                '<tr class="domino-viewentry"><td colspan="3"><b>Ordenanza Reguladora</b></td></tr>'
                + _record("Exposición pública de ordenanza", "b" * 32)
            ),
            detail1: "<div>Publicado: 08/08/2025 Empleo Público - Oferta de Empleo Adjunto</div>",
            detail2: "<div>Publicado: 02/09/2025 Normas - Ordenanzas - Ordenanza Reguladora Adjunto</div>",
            ARCHIVE: _view(),
        }

        def fetch(url, **kwargs):
            if url not in pages:
                raise AssertionError(f"Unexpected source request: {url}")
            return _Response(pages[url])

        result = PurchenaAyuntamientoAdapter("purchena").read_anuncios(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria de empleo", "Exposición pública de ordenanza"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2025-08-08")
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[1]["procedimiento"], "Ordenanzas / Ordenanza Reguladora")


if __name__ == "__main__":
    unittest.main()
