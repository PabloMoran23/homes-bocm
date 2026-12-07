import tempfile
import unittest
from pathlib import Path

from municipio.adapters.bolbaite import BolbaiteAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, folder: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">' + folder + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class BolbaiteAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_second_page(self):
        first_row = _row("11111111-1111-1111-1111-111111111111", "Convocatoria de empleo", "EXP-1", "02/12/2026")
        second_row = _row("22222222-2222-2222-2222-222222222222", "Aprobación de presupuesto", "EXP-2", "03/12/2026")
        first = ('<table id="AdvertisementBoardListPanel">' + first_row + '</table>'
                 '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/board/?wicket=one\')">Mostrar más</a>')
        second = '<table>' + first_row + second_row + '</table>'
        pages = [first, second]

        def fetch(request):
            return pages.pop(0)

        result = read_board("https://bolbaite.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        notice = next(row for row in result.anuncios if row["titulo"] == "Convocatoria de empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        adapter = BolbaiteAyuntamientoAdapter("bolbaite", base_url="https://bolbaite.sedelectronica.es")
        self.assertEqual(adapter.slug, "bolbaite")

    def test_disabled_outputs_are_empty(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "proyectos.jsonl"
            result = BolbaiteAyuntamientoAdapter("bolbaite").backfill_proyectos(path)
            self.assertEqual(result["count"], 0)
            self.assertEqual(path.read_text(encoding="utf-8"), "")


if __name__ == "__main__":
    unittest.main()
