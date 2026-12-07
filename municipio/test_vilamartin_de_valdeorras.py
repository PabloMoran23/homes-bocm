from __future__ import annotations

import json
import unittest

from municipio.adapters.vilamartin_de_valdeorras import (
    BOARD_URL,
    VilamartinDeValdeorrasAdapter,
    parse_board_page,
    parse_exposure_page,
    parse_siotuga_inventory,
    parse_siotuga_plan,
)


def _board_row(doc_id: str, title: str, category: str, page_date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">29/2026</td>
      <td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title} description</td>
      <td class="class_dateFrom">{page_date}</td>
    </tr>'''


def _page(row: str, next_url: str = "") -> str:
    next_link = f'<nav class="pagination"><a rel="next" href="{next_url}">Seguinte</a></nav>' if next_url else ""
    return f'<table class="AdvertisementBoardListPanel"><tbody>{row}</tbody></table>{next_link}'


class VilamartinAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalogue_metadata(self):
        html = _page(_board_row(
            "56e49875-17e8-4b10-a428-76337e637b1b",
            "Convocatoria Asamblea Extraordinaria", "Anuncios", "02/12/2026",
        ))
        [notice] = parse_board_page(html)
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertIn("/preview-document/56e49875-17e8-4b10-a428-76337e637b1b", notice["url"])

    def test_read_anuncios_follows_all_pages_and_deduplicates(self):
        first_id = "56e49875-17e8-4b10-a428-76337e637b1b"
        second_id = "9f05d79a-c75b-4e00-afcf-10b071fb6f7b"
        page1 = _page(_board_row(first_id, "Convocatoria", "Anuncios", "02/12/2026"), "/board/?cursor=next")
        page2 = _page(
            _board_row(second_id, "Bando corte PONTE ARNADO", "Bandos", "27/11/2026")
            + _board_row(first_id, "Convocatoria", "Anuncios", "02/12/2026")
        )
        adapter = VilamartinDeValdeorrasAdapter("vilamartin-de-valdeorras", {"request_delay_s": 0})
        responses = {
            BOARD_URL: page1,
            "https://vilamartindevaldeorras.sedelectronica.gal/board/?cursor=next": page2,
            "https://vilamartindevaldeorras.sedelectronica.gal/preview-document/" + first_id:
                '<html><embed src="/preview/pdf/one.pdf"></html>',
            "https://vilamartindevaldeorras.sedelectronica.gal/preview-document/" + second_id:
                '<html><iframe src="/preview/pdf/two.pdf"></iframe></html>',
            "https://nuevo.vilamartindevaldeorras.es/procedimentos-en-exposicion-publica/":
                "<html><main><h2>Procedementos en Curso</h2></main></html>",
        }
        adapter._get = lambda url: responses[url]
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(result.anuncios[1]["adjuntos"][0]["url"].endswith("/preview/pdf/two.pdf"))

    def test_exposure_notice_has_no_invented_publication_date(self):
        page = """<main><h1>Procedementos en Exposición Pública</h1>
          <h2>Procedementos en Curso</h2><p>Vixente</p>
          <h3>Ordenanza Municipal de Prevención e Control de Incendios</h3>
          <p>Sométese a información pública a ordenanza.</p>
          <h3>ℹ️ Como Presentar Alegacións</h3><h3>Contacto</h3></main>"""
        [notice] = parse_exposure_page(page)
        self.assertEqual(notice["fecha_publicacion"], None)
        self.assertEqual(notice["procedimiento"], "Información pública")

    def test_siotuga_plan_dates_and_metadata(self):
        rows = parse_siotuga_plan([{
            "id": "27853", "docnome": "PLAN XERAL DE ORDENACIÓN MUNICIPAL",
            "figura": "Plan Xeral de Ordenación Municipal", "fechaaddef": "2013-12-13",
            "fechadog": "2013-12-26", "estado": "vixente", "incidencias_iuris": "Afectado por resolución.",
        }])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "32088")
        self.assertEqual(rows[0]["fecha_aprob"], "2013-12-13")
        self.assertEqual(rows[0]["fecha_publicacion"], "2013-12-26")
        self.assertIn("Afectado", rows[0]["descripcion"])
        self.assertEqual(json.loads(json.dumps(rows, ensure_ascii=False))[0]["estado"], "vixente")

    def test_siotuga_inventory_keeps_only_instruments_scoped_to_municipality(self):
        rows = parse_siotuga_inventory([
            {"id": "379", "nome": "Proxecto sectorial del Parque Eólico de Cernego",
             "figura": "Proxecto sectorial", "data_ad": "2015-06-04", "data_ad_dog": "2016-07-06",
             "estado": "vixente", "ambitos": ["32088 Vilamartín de Valdeorras"]},
            {"id": "other", "nome": "Unrelated", "ambitos": ["32001 Allariz"]},
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Proxecto sectorial del Parque Eólico de Cernego")
        self.assertEqual(rows[0]["fecha_aprob"], "2015-06-04")
        self.assertEqual(rows[0]["fecha_publicacion"], "2016-07-06")


if __name__ == "__main__":
    unittest.main()
