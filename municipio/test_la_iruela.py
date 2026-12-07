"""Deterministic checks for La Iruela's all-category Gestiona board capture."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.la_iruela import LaIruelaAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(document_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        f'<td><a href="/preview-document/{document_id}">Documento</a></td></tr>'
    )


class LaIruelaBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_includes_non_urbanism_notice(self) -> None:
        first = (
            '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Convocatoria de empleo', 'Empleo')
            + '</table><a class="more_results" id="pager" '
            'href="#" onclick="wicketAjaxGet(\'/next\',null,null)">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="rows">'
            + _row('22222222-2222-4222-8222-222222222222', 'Bando de tráfico', 'Bandos')
            + '</component></ajax-response>'
        )
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            'https://lairuela.sedelectronica.es/board/',
            fetch=fake_fetch,
            delay_s=0,
            sleep=lambda _: None,
        )

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row['titulo'] for row in result.anuncios}, {'Convocatoria de empleo', 'Bando de tráfico'})
        self.assertIn('Bando de tráfico', {row['titulo'] for row in result.anuncios})

    def test_adapter_preserves_rows_and_marks_advertised_archive_gap(self) -> None:
        current = BoardResult('https://lairuela.sedelectronica.es/board/', [{'id': 'x', 'titulo': 'Bando', 'url': 'https://lairuela.sedelectronica.es/preview-document/x'}], 1, False)
        adapter = LaIruelaAyuntamientoAdapter('la-iruela')
        with patch('municipio.adapters.la_iruela.read_board', return_value=current), patch(
            'municipio.adapters.la_iruela.urllib.request.urlopen', side_effect=OSError('unavailable')
        ):
            result = adapter.read_anuncios(current.board_url)
        self.assertEqual(result.anuncios, current.anuncios)
        self.assertTrue(result.truncated)


if __name__ == '__main__':
    unittest.main()
