from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.puebla_de_don_fadrique import parse_moad_board, parse_municipal_mirror
from municipio.gestiona_board import parse_rows, read_board


class PueblaDeDonFadriqueParserTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_from_dedicated_moad_board(self) -> None:
        page = '''<table><tr class="rich-table-row">
          <td><a class="accesoTitulo">N.º 2025/0000000002</a>
          <a>CONVOCATORIA PLENO ORDINARIO 22 ENERO 2025</a>
          <i><label>Publicado el</label> <span>20/01/2025 12:18:36</span></i>
          <i><label>Fecha fin el</label> <span>31/01/2025 13:25:54</span></i></td>
        </tr></table>'''
        records = parse_moad_board(
            page,
            "https://moad.dipgra.es/moad/Gtablon_web-moad/index.htm?codOrganismo=TA164",
        )
        self.assertEqual(len(records), 1)
        row = records[0]
        self.assertEqual(row["titulo"], "CONVOCATORIA PLENO ORDINARIO 22 ENERO 2025")
        self.assertEqual(row["documento_id"], "2025/0000000002")
        self.assertEqual(row["fecha_publicacion"], "2025-01-20")
        self.assertEqual(row["fecha_fin"], "2025-01-31")
        self.assertTrue(row["url"].startswith("https://"))

    def test_mirror_keeps_unambiguous_metadata_without_inventing_a_year(self) -> None:
        page = '''<a class="anuncio" data-fuente="sede"
          href="https://puebladedonfadrique.sedelectronica.es/board">
          <span class="anuncio__f"><b>26</b><span>ago</span></span>
          <p class="meta"><span class="chip">Sede Electrónica</span>
          <span class="chip">Empleo público</span></p>
          <h3>Convocatoria de una plaza municipal</h3>
          <p class="anuncio__pie"><span>Expediente 1272/2026</span>
          <span>BOE nº 209, de 26.08.2026</span></p></a>'''
        source = "https://puebladedonfadrique.es/tablon.html"
        row = parse_municipal_mirror(page, source)[0]
        self.assertEqual(row["fecha_publicacion_texto"], "26 ago")
        self.assertNotIn("fecha_publicacion", row)
        self.assertEqual(row["categoria"], "Empleo público")
        self.assertEqual(row["expediente"], "1272/2026")
        other = page.replace("Convocatoria de una plaza municipal", "Otro anuncio")
        self.assertNotEqual(row["id"], parse_municipal_mirror(other, source)[0]["id"])

    def test_shared_gestiona_parser_keeps_non_urbanism_rows(self) -> None:
        page = '''<table><tr><td class="class_name">CONVOCATORIA DE PLENO</td>
          <td class="class_folderCode">12/2025</td>
          <td class="class_folderName">Órganos colegiados</td>
          <td class="class_boardCategory">Anuncios</td>
          <td class="class_description">Sesión ordinaria</td>
          <td class="class_dateFrom">20/01/2025</td>
          <a href="/preview-document/12345678-1234-1234-1234-123456789012">documento</a>
          </tr></table>'''
        rows = parse_rows(page, "https://puebladedonfadrique.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CONVOCATORIA DE PLENO")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-01-20")

    def test_shared_reader_walks_pages_and_retains_rows_at_a_cap(self) -> None:
        first_id = "12345678-1234-1234-1234-123456789012"
        second_id = "22345678-1234-1234-1234-123456789012"

        def row(title: str, document_id: str) -> str:
            return (
                '<tr><td class="class_name">' + title + '</td>'
                '<td class="class_folderCode">1/2025</td>'
                '<a href="/preview-document/' + document_id + '">doc</a></tr>'
            )

        first = (
            '<table>' + row("Aviso de alcaldía", first_id) + '</table>'
            '<div id="pager"><a class="more_results" '
            'onclick="wicketAjaxGet(\'/page2\')">Mostrar más</a></div>'
        )
        second = (
            '<table>' + row("Convocatoria de pleno", second_id) + '</table>'
            '<div id="pager2"><a class="more_results" '
            'onclick="wicketAjaxGet(\'/page3\')">Mostrar más</a></div>'
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://puebladedonfadrique.sedelectronica.es/board/",
            max_clicks=1,
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso de alcaldía", "Convocatoria de pleno"])
        self.assertEqual(len({x["id"] for x in result.anuncios}), 2)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
