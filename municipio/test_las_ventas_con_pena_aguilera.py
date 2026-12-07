from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.las_ventas_con_pena_aguilera import parse_bandos
from municipio.gestiona_board import read_board


def _row(title: str, document_id: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Selección de personal</td>'
        '<td class="class_boardCategory">Empleo público</td>'
        '<td class="class_description">Anuncio de convocatoria</td>'
        '<td class="class_dateFrom">03/12/2026</td>'
        '<td><a href="/preview-document/' + document_id + '">Documento</a></td></tr>'
    )


class LasVentasConPenaAguileraTests(unittest.TestCase):
    def test_bandos_files_keep_source_link_and_document_metadata(self):
        page = '''<div class="wpfd_list">
          <div class="file pdf" data-id="5506" data-catid="77">
            <h3><a class="wpfd_downloadlink" title="Bases de empleo" href="https://ventaspa.com/download/77/bandos/5506/bases.pdf">Bases de empleo</a></h3>
            <div class="file-dated"><span>Fecha modificación:</span> 11-11-2022</div>
          </div>
        </div>'''
        rows = parse_bandos(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases de empleo")
        self.assertEqual(rows[0]["fecha_modificacion"], "2022-11-11")
        self.assertEqual(rows[0]["adjuntos"], ["https://ventaspa.com/download/77/bandos/5506/bases.pdf"])

    def test_shared_gestione_reader_follows_multiple_pages_and_keeps_nonurbanism_notice(self):
        board_url = "https://ventasconpenaaguilera.sedelectronica.es/board/"
        first = (
            '<table>' + _row("Convocatoria de empleo público", "00000000-0000-0000-0000-000000000001")
            + '''</table><a class="more_results" href="#" onclick="wicketAjaxGet('/board/page2')">Mostrar más</a>'''
        )
        second = '<table>' + _row("Acta de selección", "00000000-0000-0000-0000-000000000002") + '</table>'
        pages = [first, second]

        def fake_fetch(request: Request) -> str:
            if request.full_url == board_url:
                return pages[0]
            self.assertEqual(request.full_url, "https://ventasconpenaaguilera.sedelectronica.es/board/page2")
            return pages[1]

        result = read_board(board_url, fetch=fake_fetch, sleep=lambda _delay: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Selección de personal")


if __name__ == "__main__":
    unittest.main()
