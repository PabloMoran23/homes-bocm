import unittest
from unittest.mock import patch

from municipio.adapters.valverde_de_leganes import parse_municipal_archive
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, published: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">' + published + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class ValverdeDeLeganesAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_from_municipal_archive(self):
        html = '''<div style="padding-top:10px">
          <span>Documento| <strong>Fecha de Alta:</strong> 17/04/2025</span>
          <a href="./documentos/20250417120000.pdf">Resolución de subvención para comercio local</a>
          <span><strong>Descripción:</strong> Convocatoria y resolución de ayudas a comercios</span>
        </div>'''
        records = parse_municipal_archive(
            html,
            "https://valverdedeleganes.es/plantilla.php?enlace=Anuncios",
            "Anuncios",
        )
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Resolución de subvención para comercio local")
        self.assertEqual(records[0]["fecha_publicacion"], "2025-04-17")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["url_adjunto"], "https://valverdedeleganes.es/documentos/20250417120000.pdf")

    def test_gestiona_reader_follows_additional_board_page(self):
        first_url = "https://valverdedeleganes.sedelectronica.es/board/"
        first = (
            '<div id="results">' + _row("00000000-0000-0000-0000-000000000001", "Bando de limpieza", "01/02/2025") +
            '</div><a class="more_results" onclick="wicketAjaxGet(\'/ajax/page-2\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="results"><![CDATA[' +
            _row("00000000-0000-0000-0000-000000000002", "Ayuda de emergencia social", "03/02/2025") +
            ']]></component></ajax-response>'
        )
        responses = {first_url: first, "https://valverdedeleganes.sedelectronica.es/ajax/page-2": second}

        def fetch(request):
            return responses[request.full_url]

        result = read_board(first_url, fetch=fetch, sleep=lambda _delay: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando de limpieza", "Ayuda de emergencia social"})


if __name__ == "__main__":
    unittest.main()
