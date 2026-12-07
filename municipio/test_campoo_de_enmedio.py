import unittest
from unittest.mock import patch

from municipio.adapters.campoo_de_enmedio import (
    BANDOS,
    CampooDeEnmedioAdapter,
    parse_notice_detail,
    parse_notice_list,
)
from municipio.gestiona_board import BoardResult


class CampooDeEnmedioNoticeTests(unittest.TestCase):
    def test_notice_list_retains_non_urbanism_notice_and_page_link(self):
        page = b'''<div class="cont-resto-contenido"><a href="./ampliar.php?Id_contenido=12">CALENDARIO TRIBUTARIO 2027</a></div>
        <a href="/notice/index.php?p=2">2</a>'''
        rows, links = parse_notice_list(page, BANDOS)
        self.assertEqual(rows[0]["titulo"], "CALENDARIO TRIBUTARIO 2027")
        self.assertEqual(rows[0]["documento_id"], "12")
        self.assertEqual(links, ["https://www.campoodeenmedio.org/notice/index.php?p=2"])

    def test_details_preserve_date_and_attachment_links(self):
        page = b'''<div class="todo"><div class="content">26/07/2023 AVISO DE SERVICIO
        <a href="/generico/registro_desc.php?Tipo=1&amp;Id_contenido=12&amp;Id=1">PDF aviso</a></div></div>'''
        record = parse_notice_detail(page, "https://www.campoodeenmedio.org/notice/ampliar.php?Id_contenido=12",
                                    {"documento_id": "12", "titulo": "AVISO DE SERVICIO"})
        self.assertEqual(record["fecha_publicacion"], "2023-07-26")
        self.assertEqual(record["categoria"], "Bandos")
        self.assertEqual(record["adjuntos"][0]["url"], "https://www.campoodeenmedio.org/generico/registro_desc.php?Tipo=1&Id_contenido=12&Id=1")

    def test_reader_visits_archive_page_and_unions_board_rows(self):
        pages = {
            "https://campoodeenmedio.sedelectronica.es/board/": b"<html>public board snapshot</html>",
            BANDOS: b'''<div class="cont-resto-contenido"><a href="ampliar.php?Id_contenido=12">CALENDARIO TRIBUTARIO</a></div><a href="index.php?p=2">2</a>''',
            "https://www.campoodeenmedio.org/notice/index.php?p=2": b'''<div class="cont-resto-contenido"><a href="ampliar.php?Id_contenido=13">BANDO DE NEVADAS</a></div><a href="index.php?p=1">1</a>''',
            "https://www.campoodeenmedio.org/notice/ampliar.php?Id_contenido=12": b'''<div class="todo"><div class="content">01/01/2026 CALENDARIO TRIBUTARIO</div></div>''',
            "https://www.campoodeenmedio.org/notice/ampliar.php?Id_contenido=13": b'''<div class="todo"><div class="content">02/01/2026 BANDO DE NEVADAS</div></div>''',
        }
        adapter = CampooDeEnmedioAdapter("campoo-de-enmedio", config={})
        shared = BoardResult("https://campoodeenmedio.sedelectronica.es/board/", [
            {"id": "gestiona-stable", "titulo": "CALENDARIO TRIBUTARIO", "categoria": "Bandos", "url": "https://campoodeenmedio.sedelectronica.es/preview-document/example"}
        ], 0, False)
        with patch("municipio.adapters.campoo_de_enmedio._fetch", side_effect=lambda url: pages[url]), \
             patch("municipio.adapters.campoo_de_enmedio.read_board", return_value=shared):
            result = adapter.read_anuncios(shared.board_url)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual(len(result.anuncios), 2)  # matching board title is deduplicated
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"CALENDARIO TRIBUTARIO", "BANDO DE NEVADAS"})
        bando = next(row for row in result.anuncios if row["titulo"] == "BANDO DE NEVADAS")
        self.assertEqual(bando["fecha_publicacion"], "2026-01-02")


if __name__ == "__main__":
    unittest.main()
