"""Deterministic tests for Olocau's municipal notice adapter."""
import unittest
from unittest.mock import patch

from municipio.adapters.olocau import OlocauAyuntamientoAdapter, parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">' + published + '</td></tr>'
    )


class OlocauAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notices_without_filtering(self):
        page = (
            '<table>'
            + _row("11111111-1111-1111-1111-111111111111", "Bases plaza", "Empleo Público", "03/04/2026")
            + '</table>'
        )
        from municipio.gestiona_board import parse_rows

        notices = parse_rows(page, "https://olocau.sedelectronica.es/board/")
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["titulo"], "Bases plaza")
        self.assertEqual(notices[0]["categoria"], "Empleo Público")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-04-03")
        self.assertTrue(notices[0]["url"].startswith("https://olocau.sedelectronica.es/preview-document/"))

    def test_follows_more_results_across_pages(self):
        first = (
            '<table>'
            + _row("11111111-1111-1111-1111-111111111111", "Bases plaza", "Empleo Público", "03/04/2026")
            + '</table><a class="more_results" id="pager" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        final = (
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component><component id="rows"><![CDATA['
            '<table>'
            + _row("22222222-2222-2222-2222-222222222222", "Aprobación presupuesto", "Anuncios", "04/04/2026")
            + '</table>]]></component></ajax-response>'
        )
        requests = []

        def fake_fetch(request):
            requests.append(request)
            return first if len(requests) == 1 else final

        with patch("municipio.gestiona_board._opener"):
            result = read_board(
                "https://olocau.sedelectronica.es/board/",
                fetch=fake_fetch,
                delay_s=0,
                sleep=lambda _: None,
            )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación presupuesto")

    def test_adapter_delegates_to_shared_reader(self):
        expected = object()
        with patch("municipio.adapters.olocau.read_board", return_value=expected) as reader:
            adapter = OlocauAyuntamientoAdapter("olocau", {"request_delay_s": 0})
            self.assertIs(adapter.read_anuncios("https://olocau.sedelectronica.es/board/"), expected)
        reader.assert_called_once_with("https://olocau.sedelectronica.es/board/", delay_s=0.4)

    def test_planning_inventory_preserves_grouped_document_links(self):
        page = '''<div class="legislacion"><ul>
        <li class="legis-folder"><button><span class="legis-nombre">PLAN GENERAL DE ORDENACIÓN URBANA</span></button>
          <div><ul>
            <li class="legis-file"><a class="legis-doc" href="/uploads/pg.pdf"><span class="legis-doc-nombre">Normas PG</span><span class="legis-doc-fecha">26 jun 2026</span></a></li>
            <li class="legis-folder"><button><span class="legis-nombre">Planos</span></button><div><ul>
              <li class="legis-file"><a class="legis-doc" href="/uploads/mapa.pdf"><span class="legis-doc-nombre">Plano 1</span><span class="legis-doc-fecha">26 jun 2026</span></a></li>
            </ul></div></li>
            <li class="legis-folder"><button><span class="legis-nombre">Modificación Puntual N.1</span></button><div><ul>
              <li class="legis-file"><a class="legis-doc" href="/uploads/mp1.pdf"><span class="legis-doc-nombre">Aprobación definitiva</span><span class="legis-doc-fecha">13 jul 2026</span></a></li>
            </ul></div></li>
          </ul></div>
        </li></ul></div>'''
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual([len(row["documentos"]) for row in rows], [2, 1])
        self.assertEqual(rows[0]["documentos"][0]["fecha_listado"], "2026-06-26")
        self.assertEqual(rows[1]["documentos"][0]["url"], "https://www.olocau.es/uploads/mp1.pdf")


if __name__ == "__main__":
    unittest.main()
