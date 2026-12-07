from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.almenar import AlmenarAyuntamientoAdapter, _details_from_pdf_text


def _row(doc_id: str, title: str, category: str, date: str, expediente: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://almenar.eadministracio.cat/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procediment genèric</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title} text</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _ajax(row: str, more: str | None = None) -> str:
    continuation = (
        f'<div class="more_results"><button onclick="wicketAjaxGet(\'{more}\')">more</button></div>'
        if more else '<div class="more_results" style="display:none"></div>'
    )
    return f'<ajax-response><component id="r"><![CDATA[{row}]]></component><component id="m"><![CDATA[{continuation}]]></component></ajax-response>'


class _Response:
    def __init__(self, text: str, url: str, content_type="text/html"):
        self.text = text
        self.content = text.encode("utf-8")
        self.url = url
        self.headers = {"Content-Type": content_type}

    def raise_for_status(self):
        pass


class _Session:
    def __init__(self, pages: list[str]):
        self.pages = pages
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append(url)
        if url == "https://almenar.cat/ajuntament/anuncis-1":
            return _Response(
                '<html><div id="content"><a href="/ajuntament/anuncis-1/avis-general">Avís general municipal</a></div></html>',
                url,
            )
        if "/preview-document/" in url:
            return _Response(
                '<a class="gIconLink c-button-sm" href="../?download=fixture">Descarregar una còpia</a>',
                url,
            )
        if url == "https://almenar.cat/ajuntament/anuncis-1/avis-general":
            return _Response(
                '<html><div id="content"><a href="/ajuntament/anuncis-1/avis-general/document">Document oficial</a></div></html>',
                url,
            )
        if url == "https://almenar.cat/ajuntament/anuncis-1/avis-general/document":
            return _Response("%PDF-fixture", url, "application/pdf")
        return _Response(self.pages.pop(0), url)


class AlmenarPaginationTest(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        import municipio.adapters.almenar as adapter_module

        board = "https://almenar.eadministracio.cat/board/"
        first_more = "../?page-token=2"
        second_more = "../?page-token=3"
        first = (
            '<table><tr><th>headers</th></tr>'
            + _row("11111111-1111-1111-1111-111111111111", "Edicte de notificació", "Edictes", "01/12/2026", "4/2026")
            + f'</table><div class="more_results"><button onclick="wicketAjaxGet(\'{first_more}\')">more</button></div>'
        )
        session = _Session([
            first,
            _ajax(_row("22222222-2222-2222-2222-222222222222", "Bases convocatòria auxiliar", "Anuncis", "30/11/2026", "5/2026"), second_more),
            _ajax(_row("33333333-3333-3333-3333-333333333333", "Aprovació inicial del POUM", "Planejament", "29/11/2026", "6/2026")),
        ])
        with patch.object(adapter_module.requests, "Session", lambda: session):
            result = AlmenarAyuntamientoAdapter("almenar").read_anuncios(board)

        self.assertEqual(len(result.anuncios), 4)
        self.assertEqual(result.clicks, 4)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Edicte de notificació")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(result.anuncios[1]["titulo"], "Bases convocatòria auxiliar")
        self.assertEqual(result.anuncios[1]["expediente"], "5/2026")
        self.assertEqual(result.anuncios[2]["categoria"], "Planejament")
        self.assertEqual(result.anuncios[0]["adjuntos"][0]["titulo"], "Descarregar una còpia")
        self.assertEqual(result.anuncios[3]["titulo"], "Avís general municipal")
        self.assertEqual(result.anuncios[3]["adjuntos"], [
            {"titulo": "Avís general municipal", "url": "https://almenar.cat/ajuntament/anuncis-1/avis-general"},
            {"titulo": "Document oficial", "url": "https://almenar.cat/ajuntament/anuncis-1/avis-general/document"},
        ])
        self.assertEqual(len({row["id"] for row in result.anuncios}), 4)

    def test_extracts_only_explicit_pdf_document_metadata(self):
        details = _details_from_pdf_text(
            "Expedient núm.: 1083/2024\nProcediment: Plans Estratègics de Subvencions\n"
            "Data Signatura: 07/01/2025"
        )
        self.assertEqual(details, {
            "expediente": "1083/2024",
            "procedimiento": "Plans Estratègics de Subvencions",
            "fecha_documento": "2025-01-07",
        })


if __name__ == "__main__":
    unittest.main()

