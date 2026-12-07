import json
import unittest

from municipio.adapters.alange import (AlangeAyuntamientoAdapter, parse_bandomovil_page,
                                       parse_documents, parse_planning_register)


BOARD = "https://accede.dip-badajoz.es/portal/noEstatica.do?opc_id=268&pes_cod=-1&ent_id=16&idioma=1"


class _Response:
    def __init__(self, value=None, content=b"", text=""):
        self._value = value
        self.content = content
        self.text = text

    def raise_for_status(self):
        return None

    def json(self):
        return self._value


class _FakeSession:
    headers = {}

    def __init__(self, root, section_data):
        self.root = root
        self.section_data = section_data
        self.posts = []
        self.bando_html = '''<ul class="post-list"><li><a href="/alange/4001/0"><div class="post">
        <h3>Aviso de transporte municipal</h3><div class="post-publication"><p>04-Diciembre-2026 14:29</p></div>
        <span class="badge">Info General</span><div class="comunicadobody">Horario del servicio.
        <ul class="adjuntos"><li><a href="https://www.bandomovil.com/userFiles/a.pdf">PDF</a></li></ul></div>
        </div></a></li></ul>'''

    def get(self, url, **kwargs):
        if "bandomovil.com" in url:
            return _Response(content=self.bando_html.encode("utf-8"), text=self.bando_html)
        return _Response(content=b'<html><title>Tabl\xc3\xb3n Electr\xc3\xb3nico</title><input name="CSRFToken" value="test-token"></html>')

    def post(self, url, data, **kwargs):
        self.posts.append(dict(data))
        code = data["subseccion"]
        if code == "TABLONVIRTUAL":
            return _Response(self.root)
        if data["opcion"] == "verDetalleExpediente":
            return _Response({"expediente": {}, "listaDocumentos": [], "listaHitos": []})
        return _Response(self.section_data[code])


def _doc(doc_id, title, date="14/02/2025 10:11:12"):
    return {"docId": str(doc_id), "docNom": title, "docFpu": date,
            "docFca": "28/02/2025", "codVerif": "ABC123", "docCve": "CODE",
            "docUrl": "/portal/verificarDocumentos.do?documento=%s" % doc_id}


class AlangeAdapterTests(unittest.TestCase):
    def test_reads_all_sections_and_ui_pages_without_keyword_filter(self):
        section_a = {"cod": "TAB_ANU", "nombre": "1.- Anuncios"}
        section_b = {"cod": "TAB_BAD", "nombre": "2.- Bandos"}
        # The sede sends the whole table to DataTables, which displays 10 rows per
        # visual page. Eleven rows prove that rows on the next visual page survive.
        announcements = [_doc(i, f"Aviso {i}") for i in range(1, 12)]
        announcements.append(_doc(12, "Corte de agua en el municipio"))
        session = _FakeSession(
            {"listaSubsecciones": [section_a, section_b], "listaDocumentos": [], "listaExpedientes": []},
            {"TAB_ANU": {"listaDocumentos": announcements, "listaExpedientes": []},
             "TAB_BAD": {"listaDocumentos": [_doc(20, "Bando sobre horarios")], "listaExpedientes": []}},
        )
        adapter = AlangeAyuntamientoAdapter("alange")
        adapter._session = session
        result = adapter.read_anuncios(BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 14)
        water_notice = next(r for r in result.anuncios if r["titulo"] == "Corte de agua en el municipio")
        self.assertEqual(water_notice["categoria"], "1.- Anuncios")
        self.assertEqual(water_notice["fecha_publicacion"], "2025-02-14")
        self.assertTrue(water_notice["attachment_links"][0]["url"].startswith("https://"))
        self.assertIn("TAB_BAD", {p["subseccion"] for p in session.posts})
        bando = next(r for r in result.anuncios if r["fuente"] == "bandomovil")
        self.assertEqual(bando["fecha_publicacion"], "2026-12-04")
        self.assertEqual(bando["categoria"], "Info General")
        self.assertEqual(bando["descripcion"], "Horario del servicio. PDF")

    def test_bandomovil_parser_keeps_every_category_and_attachment(self):
        page = '''<ul class="post-list">
        <li><a href="/alange/31/0"><div class="post"><h3>Empleo municipal</h3>
        <div class="post-publication"><p>12-Noviembre-2026 13:01</p></div><span class="badge">Empleo</span>
        <div class="comunicadobody">Bases publicadas.<ul class="adjuntos"><li><a href="https://www.bandomovil.com/file.pdf">bases.pdf</a></li></ul></div>
        </div></a></li><li><a href="/alange/32/0"><div class="post"><h3>Concierto</h3>
        <div class="post-publication"><p>11-Noviembre-2026 09:00</p></div><span class="badge">Info General</span>
        <div class="comunicadobody">Información cultural.</div></div></a></li></ul>'''
        rows = parse_bandomovil_page(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-12")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["attachment_links"][0]["url"], "https://www.bandomovil.com/file.pdf")

    def test_attached_expediente_document_retains_procedure_and_dates(self):
        section = {"cod": "TAB_EMP", "nombre": "3.- Empleo Público"}
        expediente = {"idExp": "42", "anno": "2025", "codigo": "7", "nombre": "Selección", "tipoDes": "Oferta de empleo"}
        detail = {"expediente": {**expediente, "fechaPublicacion": "01/03/2025", "descripcion": "Proceso selectivo"},
                  "listaDocumentos": [_doc(88, "Bases de selección")], "listaHitos": []}
        rows = parse_documents(BOARD, section, {"listaDocumentos": [], "listaExpedientes": [expediente]}, {"42": detail})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["expediente"], "2025/7")
        self.assertEqual(rows[0]["procedimiento"], "Oferta de empleo")
        self.assertEqual(rows[0]["descripcion"], "Proceso selectivo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-03-01")

    def test_sitex_register_only_returns_current_alange_records(self):
        page = '''<table><tr><th>Code</th></tr>
        <tr><td>BA/056/2011</td><td>01/07/2011</td><td>PGM</td><td>Alange</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=37249">Ver</a></td></tr>
        <tr><td>BA/016/2006</td><td>25/01/2006</td><td>NNSS</td><td>Alange</td><td>No vigente</td><td><a href="/SITEX/planeamiento?ptofigura=34875">Ver</a></td></tr>
        <tr><td>BA/001/2011</td><td>01/01/2011</td><td>PGM</td><td>Otro</td><td>Vigente</td><td><a href="?ptofigura=1">Ver</a></td></tr></table>'''
        rows = parse_planning_register(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_registro"], "2011-07-01")
        self.assertEqual(rows[0]["url"], "https://sitex.juntaex.es/SITEX/planeamiento?ptofigura=37249")


if __name__ == "__main__":
    unittest.main()
