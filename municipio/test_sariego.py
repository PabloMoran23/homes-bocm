import unittest
from unittest.mock import patch
from municipio.adapters.sariego import SariegoAyuntamientoAdapter

PAGE1='''<h1>Tablón de anuncios</h1><table><tr><td><a href="anuncio.aspx?id=1">Ficha</a></td><td><span id="lblFecha">03/12/2026 - 31/12/2026</span></td><td>Aviso de corte de agua</td></tr></table><a href="default.aspx?page=2">Siguiente</a>'''
PAGE2='''<h1>Tablón de anuncios</h1><table><tr><td><a href="anuncio.aspx?id=2">Ficha</a></td><td><span id="lblFecha">01/12/2026</span></td><td>Edicto de aprobación</td></tr></table>'''
class Response:
    headers=type('Headers',(),{'get_content_charset':lambda self:'utf-8'})()
    def __init__(self,body): self.body=body
    def __enter__(self): return self
    def __exit__(self,*args): pass
    def read(self,n): return self.body.encode()

class SariegoTests(unittest.TestCase):
    def test_non_urban_notice_and_pagination(self):
        def fake(req,timeout=0):
            url=req.full_url
            if 'page=2' in url:return Response(PAGE2)
            if 'infopublica' in url:return Response('<html><title>archivo</title></html>')
            return Response(PAGE1)
        with patch('municipio.adapters.sariego.urlopen',side_effect=fake):
            result=SariegoAyuntamientoAdapter('sariego').read_anuncios('https://sariego.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx')
        self.assertEqual(len(result.anuncios),2)
        self.assertIn('Aviso de corte de agua',[r['titulo'] for r in result.anuncios])
        self.assertEqual(result.anuncios[0]['fecha_publicacion'],'2026-12-03')
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks,3)
    def test_plan_is_verified_and_has_no_coordinates(self):
        row=SariegoAyuntamientoAdapter('sariego')._plan()[0]
        self.assertEqual(row['codigo_ine'],'33065')
        self.assertIsNone(row['lat']); self.assertIsNone(row['lon'])
        self.assertEqual(row['url_documento'],'https://www54.asturias.es/rpgur/action/publico/gestionConsulta?idInstrumento=1893&method=retrieve')
if __name__=='__main__': unittest.main()
