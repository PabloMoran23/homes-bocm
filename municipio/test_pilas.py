"""Deterministic tests for Pilas notice capture and shared pagination."""
import unittest
from unittest.mock import patch

from municipio.adapters.pilas import PilasAyuntamientoAdapter
from municipio.gestiona_board import read_board


DOC1 = "11111111-1111-4111-8111-111111111111"
DOC2 = "22222222-2222-4222-8222-222222222222"


def row(doc_id, title, description, date):
    return (
        '<tr><td class="class_name">' + title +
        '</td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<a href="/ e?" ></a>'
        '<a href="/board/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class PilasAdapterTests(unittest.TestCase):
    def test_adapter_uses_shared_gestiona_reader(self):
        expected = object()
        with patch("municipio.adapters.pilas.read_board", return_value=expected) as reader:
            self.assertIs(PilasAyuntamientoAdapter("pilas").read_anuncios("https://pilas.sedelectronica.es/board/"), expected)
            reader.assert_called_once_with("https://pilas.sedelectronica.es/board/")

    def test_non_urbanism_notice_and_multiple_pages(self):
        first = (
            '<div class="AdvertisementBoardListPanel"><table>' +
            row(DOC1, "Aviso de corte de agua", "Interrupción temporal del suministro.", "04/12/2026") +
            "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('?wicket:interface=next')\">Mostrar más</a></div>"
        )
        second = (
            '<div class="AdvertisementBoardListPanel"><table>' +
            row(DOC2, "Convenio de colaboración", "Convenio municipal publicado.", "03/12/2026") +
            '</table></div>'
        )

        def fake_fetch(request):
            return first if request.full_url.endswith("/board/") else second

        result = read_board("https://pilas.sedelectronica.es/board/", fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Aviso de corte de agua")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(result.anuncios[1]["titulo"], "Convenio de colaboración")
        self.assertTrue(all(item["url"].startswith("https://pilas.sedelectronica.es/") for item in result.anuncios))


if __name__ == "__main__":
    unittest.main()
