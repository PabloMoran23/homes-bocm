"""Deterministic tests for Santovenia's notice-board adapter."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.santovenia_de_pisuerga import (
    SantoveniaDePisuergaAyuntamientoAdapter,
    _DOWNLOAD,
    _PDF_PREVIEW,
)
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://santoveniadepisuerga.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + published + '</td></tr>'
    )


class SantoveniaAdapterTests(unittest.TestCase):
    def test_adapter_uses_shared_gestiona_reader(self) -> None:
        expected = BoardResult(BOARD, [], 0, False)
        with patch("municipio.adapters.santovenia_de_pisuerga.read_board", return_value=expected) as reader:
            result = SantoveniaDePisuergaAyuntamientoAdapter("santovenia-de-pisuerga").read_anuncios(BOARD)
        self.assertIs(result, expected)
        reader.assert_called_once_with(BOARD, insecure_ssl=False, delay_s=0.4)

    def test_shared_reader_keeps_non_urbanism_notices_and_paginates(self) -> None:
        page1 = (
            '<table><tbody>'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo Público", "04/12/2026")
            + '</tbody></table><a id="pager" class="more_results" onclick="wicketAjaxGet(\'/next/1\')">Más</a>'
        )
        page2 = (
            _row("00000000-0000-0000-0000-000000000002", "Bando municipal", "Anuncios", "03/12/2026")
            + '<a id="pager2" class="more_results" onclick="wicketAjaxGet(\'/next/2\')">Más</a>'
        )
        page3 = _row("00000000-0000-0000-0000-000000000003", "Subvenciones", "Subvenciones", "02/12/2026")
        responses = iter([page1, page2, page3])

        def fetch(_request):
            return next(responses)

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _delay: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(result.anuncios[0]["url"], "https://santoveniadepisuerga.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_disabled_outputs_are_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "projects.jsonl"
            result = SantoveniaDePisuergaAyuntamientoAdapter("santovenia-de-pisuerga").backfill_proyectos(output)
            self.assertTrue(result["disabled"])
            self.assertEqual(output.read_text(encoding="utf-8"), "")

    def test_preview_page_exposes_pdf_and_download_routes(self) -> None:
        markup = (
            '<iframe id="document" src="/preview/pdf/file.pdf"></iframe>'
            '<a href="../?download=1"><span class="icon-pdf2"></span>Descargar una copia</a>'
        )
        self.assertEqual(_PDF_PREVIEW.search(markup).group(1), "/preview/pdf/file.pdf")
        self.assertEqual(_DOWNLOAD.search(markup).group(1), "../?download=1")


if __name__ == "__main__":
    unittest.main()
