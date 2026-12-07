import unittest
from unittest.mock import Mock

from municipio.adapters.potes import BOARD_URL, BOC_URL, PotesAyuntamientoAdapter, parse_boc_page
from municipio.gestiona_board import BoardResult


def boc_item(title, code, published, blob_id, section="2.2.Cursos, Oposiciones y Concursos"):
    return f'''
    <div class="anuncio"><p><strong class="titulo">{title}</strong></p>
      <div class="columnas"><div><div class="col-izq"><div class="enlaces"><div class="enlace">
        <a href="https://boc.cantabria.es/boces/verAnuncioAction.do?idAnuBlob={blob_id}">PDF ({code} - 200 Kb)</a>
      </div></div></div><div class="col-dcha"><div class="fecha"><div class="fecha-completa">{published}</div></div>
        <div class="categorias"><div class="categoria seccion"><a>{section}</a></div>
        <div class="categoria emisor"><a>Ayuntamiento de Potes</a></div>
        <div class="categoria Topic"><a>ORD</a></div></div>
      </div></div></div></div>'''


class PotesAnnouncementTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        html = boc_item(
            "Bases para cubrir una plaza de auxiliar administrativo",
            "BOC-2026-8872", "12/11/2026", "442946",
        )
        rows, links, total = parse_boc_page(html, BOC_URL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Bases para cubrir una plaza de auxiliar administrativo")
        self.assertEqual(row["fecha_publicacion"], "2026-11-12")
        self.assertEqual(row["categoria"], "2.2.Cursos, Oposiciones y Concursos")
        self.assertEqual(row["procedimiento"], "ORD")
        self.assertEqual(row["codigo_boc"], "BOC-2026-8872")
        self.assertEqual(row["url"], "https://boc.cantabria.es/boces/verAnuncioAction.do?idAnuBlob=442946")
        self.assertEqual(links, [])
        self.assertIsNone(total)

    def test_reader_follows_all_exposed_archive_pages(self):
        page2 = "https://www.cantabria.es/web/boc/todos?p=2"
        first_html = boc_item(
            "Convocatoria de empleo público",
            "BOC-2026-1", "12/11/2026", "1001",
        ) + f'<div class="pagination"><a href="{page2}">2</a></div><div class="pagination-results">Mostrando el intervalo 1 - 1 de 2 resultados.</div>'
        second_html = boc_item(
            "Aprobación definitiva del presupuesto municipal",
            "BOC-2026-2", "13/11/2026", "1002", "4.1.Actuaciones en materia Presupuestaria",
        )
        fake_session = Mock()
        fake_session.headers = {}
        fake_session.get.side_effect = [
            Mock(status_code=200, text=first_html, url=BOC_URL, raise_for_status=Mock()),
            Mock(status_code=200, text=second_html, url=page2, raise_for_status=Mock()),
        ]
        board_result = BoardResult(BOARD_URL, [], 0, False)
        adapter = PotesAyuntamientoAdapter("potes", config={"request_delay_s": 0})

        result = adapter.read_anuncios(
            BOARD_URL,
            board_reader=Mock(return_value=board_result),
            session=fake_session,
            sleep=lambda _: None,
        )

        self.assertEqual(fake_session.get.call_count, 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(
            {row["fecha_publicacion"] for row in result.anuncios},
            {"2026-11-12", "2026-11-13"},
        )


if __name__ == "__main__":
    unittest.main()
