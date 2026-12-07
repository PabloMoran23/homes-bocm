import unittest
from unittest.mock import patch

from municipio.adapters.coiros import (
    BOARD_URL,
    CoirosAyuntamientoAdapter,
    _detail_fields,
    _listing_page,
)


def listing(page, category, date, title, detail):
    return f'''<html><body><div class="noticia"><h3><a href="{detail}">{category}</a></h3>
      <p class="fecha">{date}</p><p>{title}</p></div>
      <a href="/sxc/es/informacion/tablon/index.html?page=1">1</a>
      <a href="/sxc/es/informacion/tablon/index.html?page=2">2</a>
      </body></html>'''


def detail(category, date, title, expediente, procedure):
    return f'''<div class="col-md-9 fondoContendor">
      <div class="row"><div class="col-7 col-md-9"><h2>{category}</h2></div>
      <div>{date}</div></div><p class="top40">{title}</p>
      <div class="article"><p>EXP: {expediente}</p><p>{procedure}</p>
      <p>Publicado para coñecemento público.</p></div>
      <div class="listado-pag"><a href="/sxc/export/files/base.pdf">Documento base</a></div>
      </div>'''


class CoirosNoticeBoardTests(unittest.TestCase):
    def test_listing_and_detail_preserve_source_metadata(self):
        rows, pages, confirmed_empty = _listing_page(
            listing(1, "Secretaría", "04/06/2026", "Anuncio de exposición pública", "/item.html"),
            BOARD_URL,
        )
        self.assertFalse(confirmed_empty)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Secretaría")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-04")
        self.assertEqual(len(pages), 2)
        fields = _detail_fields(
            detail("Intervención", "04/06/2026", "Anuncio de exposición pública", "2026/E004/000001", "Información pública"),
            "https://sede.coiros.es/item.html",
        )
        self.assertEqual(fields["expediente"], "2026/E004/000001")
        self.assertEqual(fields["procedimiento"], "Información pública")
        self.assertEqual(fields["adjuntos"][0]["url"], "https://sede.coiros.es/sxc/export/files/base.pdf")

    def test_all_pages_and_non_urbanism_notice_are_captured(self):
        detail_one = "https://sede.coiros.es/sxc/es/informacion/tablon/2026/notice1.html"
        detail_two = "https://sede.coiros.es/sxc/es/informacion/tablon/2026/notice2.html"
        first_url = BOARD_URL
        second_url = BOARD_URL + "?page=2"
        pages = {
            first_url: listing(1, "Secretaría", "01/02/2026", "Exposición pública dunha ordenanza", detail_one),
            second_url: listing(2, "SERVIZOS SOCIAIS", "03/02/2026", "Axudas municipais para libros", detail_two),
            detail_one: detail("Secretaría", "01/02/2026", "Exposición pública dunha ordenanza", "2026/E001/000001", "Ordenanza"),
            detail_two: detail("SERVIZOS SOCIAIS", "03/02/2026", "Axudas municipais para libros", "2026/E002/000002", "Convocatoria de subvencións"),
        }
        adapter = CoirosAyuntamientoAdapter("coiros", {"request_delay_s": 0})
        with patch.object(adapter, "_fetch", side_effect=lambda url: pages[url]):
            result = adapter.read_anuncios(first_url)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Axudas municipais para libros")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-02-03")
        self.assertTrue(result.anuncios[0]["id"].startswith("coiros-tablon-"))


if __name__ == "__main__":
    unittest.main()
