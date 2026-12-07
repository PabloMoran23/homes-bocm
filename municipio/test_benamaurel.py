from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.benamaurel import BenamaurelAyuntamientoAdapter
from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, category: str, date: str = "06/12/2026") -> str:
    return f'''<tr><td class="class_name"><a href="https://benamaurel.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento municipal</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class BenamaurelAdapterTests(unittest.TestCase):
    def test_planning_parser_keeps_approved_date_and_documents(self) -> None:
        docs = "".join(
            f'<a href="https://ws041.juntadeandalucia.es/medioambiente/situadifusion/pages/descargaDocumentos.jsf?doc={i}">Documento {i}</a>'
            for i in range(10)
        )
        page = f"<h1>Planeamiento urbanístico</h1><p>Normas Subsidiarias aprobadas el 28/11/2002</p>{docs}"
        result = BenamaurelAyuntamientoAdapter.parse_planning_page(page)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["fecha_aprob"], "2002-11-28")
        self.assertEqual(len(result[0]["documentos"]), 10)

    def test_non_urbanism_notice_is_not_filtered_and_dates_are_iso(self) -> None:
        page = "<html><table>" + row("00000000-0000-0000-0000-000000000001", "Convocatoria de pleno", "Órganos de gobierno") + "</table></html>"
        result = read_board("https://benamaurel.sedelectronica.es/board/", fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de pleno")
        self.assertEqual(result.anuncios[0]["categoria"], "Órganos de gobierno")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertFalse(result.truncated)

    def test_reader_collects_every_page(self) -> None:
        first = "<html><table>" + row("00000000-0000-0000-0000-000000000001", "Aviso", "Anuncios") + "</table><div id=\"idmore\" class=\"more_results\" onclick=\"wicketAjaxGet('../?step=2')\"></div>"
        second = "<ajax-response><component id=\"rows\"><![CDATA[<table>" + row("00000000-0000-0000-0000-000000000002", "Bando", "Anuncios") + "</table>]]></component><component id=\"idmore\"><![CDATA[<div id=\"idmore\" style=\"display:none\"></div>]]></component></ajax-response>"
        responses = iter((first, second))
        with patch("municipio.gestiona_board._opener"):
            result = read_board(
                "https://benamaurel.sedelectronica.es/board/",
                fetch=lambda request: next(responses), sleep=lambda _: None,
            )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
