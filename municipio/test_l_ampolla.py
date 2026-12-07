import unittest
from urllib.request import Request

from municipio.adapters.l_ampolla import LAmpollaAyuntamientoAdapter


BOARD = "https://ampolla.eadministracio.cat/board/"


def row(doc_id, title, expediente, procedure, category, description, date):
    return f'''<tr>
      <td class="class_name" data-label="Document"><a href="https://ampolla.eadministracio.cat/preview-document/{doc_id}" title="{title}">internal_file_name</a></td>
      <td class="class_folderCode" data-label="Expedient">{expediente}</td>
      <td class="class_folderName" data-label="Procediment">{procedure}</td>
      <td class="class_boardCategory" data-label="Categoria">{category}</td>
      <td class="class_description" data-label="Descripció">{description}</td>
      <td class="class_dateFrom" data-label="Data de Publicació"><span>{date}</span></td>
    </tr>'''


class LAmpollaBoardTests(unittest.TestCase):
    def test_paginates_and_keeps_non_urbanism_notice_and_source_metadata(self):
        first_id = "16ba9915-2b7e-4483-94b1-4fac7bc6dd38"
        second_id = "b8b22c6d-54ca-43c9-8520-6d0a6c8668ff"
        first = f'''<table class="AdvertisementBoardListPanel"><tbody>
        {row(first_id, "Convocatòria de borsa de treball de monitor/a", "12/2026", "Selecció de personal", "Personal", "Borsa de treball temporal", "18/11/2026")}
        </tbody></table><div class="more_results" id="pager"><button onclick="wicketAjaxGet('/next')">Veure'n més</button></div>'''
        second_row = row(second_id, "Aprovació inicial projecte de drenatge", "2233/2025", "Contractacions", "Urbanisme", "Projecte de drenatge urbà", "03/12/2026")
        ajax = f'''<ajax-response>
        <component id="table"><![CDATA[<table><tbody>{second_row}</tbody></table>]]></component>
        <component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>
        </ajax-response>'''
        requested = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else ajax

        result = LAmpollaAyuntamientoAdapter("l-ampolla").read_anuncios(
            BOARD, fetch=fake_fetch, delay_s=0
        )

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_id = {notice["documento_id"]: notice for notice in result.anuncios}
        employment = by_id[first_id]
        self.assertEqual(employment["titulo"], "Convocatòria de borsa de treball de monitor/a")
        self.assertEqual(employment["categoria"], "Personal")
        self.assertEqual(employment["procedimiento"], "Selecció de personal")
        self.assertEqual(employment["expediente"], "12/2026")
        self.assertEqual(employment["fecha_publicacion"], "2026-11-18")
        self.assertEqual(employment["url"], f"https://ampolla.eadministracio.cat/preview-document/{first_id}")
        self.assertEqual(by_id[second_id]["categoria"], "Urbanisme")


if __name__ == "__main__":
    unittest.main()
