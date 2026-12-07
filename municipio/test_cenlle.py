import unittest

from municipio.adapters.cenlle import CenlleAyuntamientoAdapter, parse_board


def board_page(rows: str) -> str:
    return f"""<html><table><tbody>{rows}</tbody></table></html>"""


def board_row(doc_id: str, title: str, category: str, published: str) -> str:
    return f"""<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-7</td>
      <td class="class_folderName">Procedemento de selección</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title} descrición</td>
      <td class="class_dateFrom">{published}</td>
    </tr>"""


def home_item(doc_id: str, title: str) -> str:
    return f"""<ul class="advertisement"><li><a href="https://cenlle.sedelectronica.gal/preview-document/{doc_id}">{title}</a><span>{title}</span></li></ul>"""


class CenlleParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_fields_and_date(self):
        rows = parse_board(board_page(board_row(
            "b9a96ab8-c353-444e-8aa1-1bbab9cdf331",
            "Convocatoria de emprego auxiliar administrativo",
            "Emprego público",
            "12/05/2026",
        )))
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertIn("emprego", notice["titulo"])
        self.assertEqual(notice["categoria"], "Emprego público")
        self.assertEqual(notice["procedimiento"], "Procedemento de selección")
        self.assertEqual(notice["expediente"], "EXP-7")
        self.assertEqual(notice["fecha_publicacion"], "2026-05-12")
        self.assertEqual(notice["url"], "https://cenlle.sedelectronica.gal/preview-document/b9a96ab8-c353-444e-8aa1-1bbab9cdf331")

    def test_home_feed_paginates_and_unions_unique_stable_documents(self):
        docs = [
            "b9a96ab8-c353-444e-8aa1-1bbab9cdf331",
            "c9a96ab8-c353-444e-8aa1-1bbab9cdf332",
            "d9a96ab8-c353-444e-8aa1-1bbab9cdf333",
        ]
        first_url = "?x=page-one"
        second_url = "?x=page-two"
        home1 = f"""<html>{home_item(docs[0], "Emprego público")}
          <button onclick="wicketAjaxGet('{first_url}')">Máis publicacións</button></html>"""
        page1 = f"""<?xml version="1.0"?><ajax-response>
          <component id="row2"><![CDATA[{home_item(docs[1], "Ordenanza municipal")}
          <button onclick="wicketAjaxGet('{second_url}')">Máis publicacións</button>]]></component>
        </ajax-response>"""
        page2 = f"""<?xml version="1.0"?><ajax-response>
          <component id="row3"><![CDATA[{home_item(docs[2], "Subvencións municipais")}]]></component>
        </ajax-response>"""
        requested = []

        def fake_fetch(url, headers=None):
            requested.append((url, headers or {}))
            if url == "https://example.test/board":
                # Board and home both expose the first notice; the union deduplicates it.
                return board_page(board_row(docs[0], "Emprego público", "Emprego", "01/02/2026"))
            if url == "https://cenlle.sedelectronica.gal/info.0":
                return home1
            if url.endswith("page-one"):
                return page1
            if url.endswith("page-two"):
                return page2
            if "/preview-document/" in url:
                return '<div>Data de creación 01-feb-2026</div><iframe src="/preview/pdf/test.pdf"></iframe>'
            raise AssertionError(url)

        result = CenlleAyuntamientoAdapter("cenlle").read_anuncios(
            "https://example.test/board", fetch=fake_fetch
        )
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)
        self.assertIn("https://cenlle.sedelectronica.gal/info.0?x=page-one", [x[0] for x in requested])
        self.assertTrue(all(row["id"].startswith("cenlle-espublico-") for row in result.anuncios))
        self.assertEqual(result.anuncios[0]["fecha_documento"], "2026-02-01")
        self.assertEqual(result.anuncios[0]["adjuntos"][0]["url"], "https://example.test/preview/pdf/test.pdf")


if __name__ == "__main__":
    unittest.main()
