import unittest
from unittest.mock import patch

from municipio.adapters.villanueva_del_arzobispo import (
    WEB_ARCHIVE, VillanuevaDelArzobispoAdapter, parse_archive_page,
)
from municipio.gestiona_board import BoardResult

PAGE_ONE = '''<html><article id="post-1"><h2 class="entry-title"><a href="https://villanuevadelarzobispo.es/aviso-agua/">Corte de agua</a></h2><time datetime="2026-03-04T10:00:00+00:00">4 marzo, 2026</time><div class="entry-content">Aviso municipal de suministro.</div></article><a class="next page-numbers" href="https://villanuevadelarzobispo.es/category/areas/tablon-de-anuncios/page/2/">Siguiente página</a></html>'''
PAGE_TWO = '''<html><article id="post-2"><h2 class="entry-title"><a href="https://villanuevadelarzobispo.es/ordenanza/">Ordenanza de uso de espacios</a></h2><time datetime="2026-02-01">1 febrero, 2026</time></article></html>'''


class VillanuevaDelArzobispoTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_date(self):
        rows, next_page = parse_archive_page(PAGE_ONE, WEB_ARCHIVE)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Corte de agua")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(rows[0]["url"], "https://villanuevadelarzobispo.es/aviso-agua/")
        self.assertIsNotNone(next_page)

    def test_archive_pagination_and_union_with_sede(self):
        adapter = VillanuevaDelArzobispoAdapter("villanueva-del-arzobispo", {})
        sede = BoardResult("https://villanuevadelarzobispo.sedelectronica.es/board/", [{"id":"gestiona-1","titulo":"Aviso sede"}], 0, False)
        class Response:
            def __init__(self, text, url): self.text, self.url = text, url
            def raise_for_status(self): pass
        class Session:
            def __init__(self): self.headers = {}; self.calls=[]
            def get(self, url, timeout):
                self.calls.append(url)
                return Response(PAGE_ONE if len(self.calls)==1 else PAGE_TWO, url)
        session=Session()
        with patch("municipio.adapters.villanueva_del_arzobispo.read_board", return_value=sede), patch("municipio.adapters.villanueva_del_arzobispo.requests.Session", return_value=session):
            result=adapter.read_anuncios("https://villanuevadelarzobispo.sedelectronica.es/board/")
        self.assertEqual(len(session.calls), 2)
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Aviso sede", "Corte de agua", "Ordenanza de uso de espacios"})


if __name__ == "__main__":
    unittest.main()
