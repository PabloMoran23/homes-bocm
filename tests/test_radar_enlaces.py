from radar_fuentes import enlaces as e


def test_url_publica_madrid():
    assert e.url_publica('https://www-s.madrid.es/VSURB_WBVISOR/seguimiento/expGestion.iam?figura=UE.02.41') == \
        'https://servpub.madrid.es/VSURB_WBVISOR/seguimiento/expGestion.iam?figura=UE.02.41'
    assert e.url_publica('https://servpub.madrid.es/VSURB_WBVISOR/seguimiento/expPlaneamiento.iam?exp=716%2F2002%2F00010%26infoPubli=true') == \
        'https://servpub.madrid.es/VSURB_WBVISOR/seguimiento/expPlaneamiento.iam?exp=716%2F2002%2F00010&infoPubli=true'
    # Fuera del visor no se toca nada.
    assert e.url_publica('https://www.madrid.es/a%26b') == 'https://www.madrid.es/a%26b'
    assert e.url_publica('  ') is None


def _det(url, titulo, cuerpo=''):
    return [m for m, d in e.DETECTORES if d(url, titulo, cuerpo)]


def test_gestiona():
    u = 'https://soria.sedelectronica.es/preview-document/x'
    assert _det(u, 'Sede Electrónica de Soria - Página deshabilitada') == ['gestiona_deshabilitada']
    assert _det(u, 'Seu Electrònica Gandia - Document') == []
    assert _det(u, 'Sede', 'La página solicitada se encuentra deshabilitada en estos momentos') == ['gestiona_deshabilitada']
    # Otro sitio con la misma palabra no cuenta.
    assert _det('https://ejemplo.es/x', 'Página deshabilitada') == []


def test_madrid():
    assert _det('https://www-s.munimadrid.es/mantenimiento/indexServicioNoDisponible.html', 'www.madrid.es') == \
        ['madrid_servicio_no_disponible']
    assert _det('https://servpub.madrid.es/VSURB_WBVISOR/seguimiento/expPlaneamiento.iam?exp=1',
                'Error', 'Error en la aplicación. Pongase en contacto') == ['madrid_visor_error']
    # La ficha válida dice «no existe» en su texto: no es un error.
    assert _det('https://servpub.madrid.es/VSURB_WBVISOR/seguimiento/expPlaneamiento.iam?exp=1',
                'Planeamiento de Desarrollo', 'si no existe documentación') == []


def test_urls_de_ficha():
    d = {'tarjeta': {'enlace': 'https://a/1'}, 'tramites': [{'url': 'https://a/1'}, {'url': None}],
         'investigacion': {'datos': [{'fuenteUrl': 'https://b/2'}], 'hallazgos': [{'fuenteUrl': 'x'}]}}
    assert e.urls_de_ficha(d) == ['https://a/1', 'https://b/2']
