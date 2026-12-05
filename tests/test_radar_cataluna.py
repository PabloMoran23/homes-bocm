"""Lectura de cédulas de habitabilidad y certificados energéticos de Cataluña.

Sin red: los casos reproducen registros reales de los datasets 3pqu-s3ga y
j6ii-t3w2 (auditoría de Radar del 5-dic-2026).
"""
import unittest
from datetime import date

from radar_fuentes import cataluna as c


class Munis:
    def resolver(self, nombre, provincia):
        return 'x', nombre, provincia


def ced(rc, sol, res='', num='', estat='Atorgada', pis='1', porta='1', via='Rosselló', n='219'):
    return {'numero_cedula': num, 'estat_cedula': estat, 'referencia_cadastral': rc, 'tipusvia': 'Carrer', 'nomvia': via,
            'numinici': n, 'pis': pis, 'porta': porta, 'municipi': 'Barcelona', 'provincia': 'Barcelona', 'superficie_util': '80',
            'data_solicitud': sol, 'data_resolucio': res, 'latitud': '41.39', 'longitud': '2.16'}


def cee(rc, entrada, motiu, tramit, any_c='', us="Habitatge individual en bloc d'habitatges", num=None, normativa='', rehab=''):
    return {'num_cas': num or f'{rc}-{entrada}-{motiu[:4]}', 'adre_a': 'Carrer Avenir', 'numero': '12', 'poblacio': 'Cerdanyola del Vallès',
            'nom_provincia': 'Barcelona', 'referencia_cadastral': rc, 'metres_cadastre': '370', 'any_construccio': any_c,
            'us_edifici': us, 'motiu_de_la_certificacio': motiu, 'tipus_tramit': tramit, 'tipus_terciari': '',
            'normativa_construcci': normativa, 'rehabilitacio_energetica': rehab, 'latitud': '41.49', 'longitud': '2.14',
            'data_entrada': entrada}


def una(ced_por, cee_por=None, desde=date(2023, 1, 1)):
    filas = c.construir(ced_por, cee_por or {}, Munis(), desde)
    return filas[0] if filas else None


class Expediente(unittest.TestCase):
    def test_expediente(self):
        self.assertEqual(c.expediente('CHB02855424008'), 'CHB02855424')
        self.assertEqual(c.expediente('CHB00622426001'), 'CHB00622426')
        self.assertIsNone(c.expediente(''))
        self.assertIsNone(c.expediente(None))


class Cedulas(unittest.TestCase):
    P = '9529409DF2892H'

    def test_renovaciones_de_pisos_sueltos_fuera(self):
        """Rosselló 219: edificio de 1900 con cédulas desde 1997; en 2026 cuatro pisos
        nunca vistos piden cédula, cada uno con su expediente y su certificado de compraventa."""
        p = self.P
        historial = [ced(p + f'00{i:02d}XX', f'{1997 + i}-03-01T00:00:00.000', num=f'CHB0{i}00{97 + i}001') for i in range(10)]
        nuevas = [ced(p + '0008ZA', '2026-01-30', '2026-02-26', 'CHB00622426001'),
                  ced(p + '0007BP', '2026-02-11', '2026-03-12', 'CHB00904526001'),
                  ced(p + '0018TK', '2026-05-20', estat='En tramitació'),
                  ced(p + '0006LO', '2026-05-29', estat='En tramitació')]
        certs = [cee(p + '0008ZA', '2026-01-30', 'Certificació voluntària', 'Edificis existents', '1900', normativa='Abans de 1979'),
                 cee(p + '0007BP', '2026-02-12', 'Compravenda', 'Edificis existents', '1900', normativa='Abans de 1979')]
        self.assertIsNone(una({p: historial + nuevas}, {p: certs}))

    def test_cuatro_pisos_edificio_1963_sin_obra_fuera(self):
        """El Vendrell: 4 solicitudes en 5 días, en tramitación, edificio de 1963 con
        certificados de compraventa y alquiler de esos mismos pisos."""
        p = '6101301CF7660N'
        ceds = [ced(p + s, d, estat='En tramitació') for s, d in
                (('0004IY', '2026-05-10'), ('1001EQ', '2026-05-15'), ('0002YR', '2026-05-15'), ('0003UT', '2026-05-15'))]
        certs = [cee(p + '0004IY', '2026-05-11', 'Compravenda', 'Edificis existents', '1963', normativa='Abans de 1979'),
                 cee(p + '0002YR', '2026-05-16', 'Lloguer', 'Edificis existents', '1963', normativa='Abans de 1979')]
        self.assertIsNone(una({p: ceds}, {p: certs}))

    def test_bloque_que_entra_en_uso_con_solicitudes_separadas(self):
        """Sentmenat: 21 cédulas en dos días, cada una con su expediente (sufijo 001),
        bloque CTE 2006 vendido entero en 2023: se publica como entrada en uso, sin hablar de obra."""
        p = '8470417DG2087S'
        ceds = [ced(p + f'{i:04d}XX', '2026-01-14' if i < 7 else '2026-01-15', '2026-02-12', f'CHB00{1970 + i:04d}26001')
                for i in range(21)]
        certs = [cee(p, '2023-07-07', 'Compravenda', 'Edificis existents', us="Bloc d'habitatges plurifamiliar", normativa='CTE 2006')]
        f = una({p: ceds}, {p: certs})
        self.assertEqual(f['tipo'], 'Primera ocupación')
        self.assertEqual(f['viviendas'], 21)
        self.assertEqual(f['fecha_concesion'], date(2026, 2, 12))
        self.assertIn('entra en uso de golpe', f['resumen'])
        self.assertNotIn('edificio nuevo', f['resumen'].lower())

    def test_pocas_solicitudes_separadas_fuera(self):
        """Seis pisos con solicitudes separadas el mismo día: no basta para un bloque."""
        p = '0051628DG7045S'
        ceds = [ced(p + f'{i:04d}XX', '2024-04-16', '2024-06-11', f'CHG0048{60 + i}24001') for i in range(6)]
        self.assertIsNone(una({p: ceds}))

    def test_solicitud_conjunta_edificio_nuevo(self):
        p = '0343809DG4104S'
        ceds = [ced(p + f'{i:04d}XX', '2024-01-05', '2024-02-05', f'CHB00144424{i:03d}') for i in range(1, 29)]
        certs = [cee(p, '2023-11-20', 'Nova construcció o gran rehabilitació', 'Edificis acabats', '2023',
                     us="Bloc d'habitatges plurifamiliar", normativa='CTE 2019')]
        f = una({p: ceds}, {p: certs})
        self.assertEqual(f['tipo'], 'Primera ocupación')
        self.assertEqual(f['viviendas'], 28)
        self.assertEqual(f['hito_fecha'], date(2024, 1, 5))
        self.assertEqual(f['fecha_concesion'], date(2024, 2, 5))       # resolución, no solicitud
        self.assertIn('misma solicitud (expediente CHB00144424)', f['resumen'])
        self.assertIn('edificio nuevo que entra en uso', f['resumen'])

    def test_fecha_concesion_es_la_resolucion(self):
        """Antes se daba la última fecha de solicitud (15/01) como concesión; la resolución es del 12/02."""
        p = '8470417DG2087S'
        ceds = [ced(p + f'{i:04d}XX', '2026-01-14' if i < 7 else '2026-01-15', '2026-02-12', f'CHB00198326{i:03d}')
                for i in range(1, 22)]
        f = una({p: ceds})
        self.assertEqual(f['fecha_concesion'], date(2026, 2, 12))
        self.assertEqual(f['hito_fecha'], date(2026, 1, 14))
        self.assertIn('otorgadas el 12/02/2026', f['resumen'])

    def test_sin_resolver_no_hay_fecha_de_concesion(self):
        p = '0359029DF0605N'
        ceds = [ced(p + f'{i:04d}XX', '2026-11-02', estat='En tramitació') for i in range(6)]
        f = una({p: ceds})
        self.assertEqual(f['tipo'], 'Primera ocupación')
        self.assertIsNone(f['fecha_concesion'])
        self.assertIn('en tramitación', f['resumen'])

    def test_rehabilitacion_de_edificio_antiguo(self):
        """Tallers 44: edificio de 1870, ocho viviendas en una solicitud. La fila
        «En tramitació» de 2023 no se cierra; el dataset añade en 2025 la otorgada con número."""
        p = '0420906DF3802A'
        rcs = [p + f'00{i:02d}XX' for i in range(3, 11)]
        ceds = [ced(p + '0001FO', '1988-04-07', estat='Arxivada')]
        ceds += [ced(rc, '2023-08-28', estat='En tramitació') for rc in rcs]
        ceds += [ced(rc, '2025-06-13', '2025-06-25', f'CHB03826725{i:03d}') for i, rc in enumerate(rcs[:7], 1)]
        certs = [cee(rcs[0], '2023-05-28', 'Compravenda', 'Edificis existents', '1870', normativa='Abans de 1979')]
        f = una({p: ceds}, {p: certs})
        self.assertEqual(f['tipo'], 'Primera ocupación')
        self.assertEqual(f['viviendas'], 8)
        self.assertEqual(f['fecha_concesion'], date(2025, 6, 25))
        self.assertIn('Edificio existente', f['resumen'])
        self.assertIn('1870', f['resumen'])

    def test_anyo_del_certificado_de_obra_nueva_no_es_indicio(self):
        """Ocho pisos en una solicitud y certificado «Nova construcció» con año 1950
        (el del Catastro): edificio nuevo, no existente."""
        p = '2222222DF2222B'
        ceds = [ced(p + f'{i:04d}XX', '2025-06-02', '2025-07-01', f'CHB01234525{i:03d}') for i in range(1, 9)]
        certs = [cee(p, '2025-04-10', 'Nova construcció', 'Edificis acabats', '1950', us="Bloc d'habitatges plurifamiliar",
                     normativa='CTE 2019')]
        f = una({p: ceds}, {p: certs})
        self.assertEqual(f['tipo'], 'Primera ocupación')
        self.assertIn('edificio nuevo que entra en uso', f['resumen'])
        self.assertNotIn('Edificio existente', f['resumen'])
        self.assertNotIn('año de construcción declarado 1950', f['resumen'])

    def test_derribo_y_obra_nueva_gana_al_historial(self):
        """Parcela con cédulas desde 2000 y certificados de compraventa del edificio viejo;
        luego certificado «Nova construcció» y doce viviendas en una solicitud."""
        p = '6585501DF3868F'
        viejas = [ced(p + f'00{i:02d}YY', '2000-03-01', '2000-03-20', f'CHB0{i}00000001') for i in range(3)]
        nuevas = [ced(p + f'1{i:03d}XX', '2025-09-01', '2025-10-01', f'CHB05555525{i:03d}') for i in range(1, 13)]
        certs = [cee(p + '0001YY', '2019-05-01', 'Compravenda', 'Edificis existents', '1925', normativa='Abans de 1979'),
                 cee(p, '2025-07-15', 'Nova construcció', 'Edificis acabats', '2025', us="Bloc d'habitatges plurifamiliar",
                     normativa='CTE 2019')]
        f = una({p: viejas + nuevas}, {p: certs})
        self.assertEqual(f['tipo'], 'Primera ocupación')
        self.assertEqual(f['viviendas'], 12)
        self.assertIn('edificio nuevo que entra en uso', f['resumen'])
        self.assertIn('derribo y obra nueva', f['resumen'])
        self.assertNotIn('Edificio existente', f['resumen'])

    def test_gran_rehabilitacion_con_historial_sigue_como_rehabilitacion(self):
        """Con «Nova construcció o gran rehabilitació» el historial sí cuenta."""
        p = '3333333DF3333C'
        viejas = [ced(p + f'00{i:02d}YY', '2001-03-01', '2001-03-20', f'CHB0{i}00000101') for i in range(3)]
        nuevas = [ced(p + f'1{i:03d}XX', '2025-09-01', '2025-10-01', f'CHB06666625{i:03d}') for i in range(1, 7)]
        certs = [cee(p, '2025-07-15', 'Nova construcció o gran rehabilitació', 'Edificis acabats', '1920',
                     us="Bloc d'habitatges plurifamiliar")]
        f = una({p: viejas + nuevas}, {p: certs})
        self.assertIn('Edificio existente', f['resumen'])
        self.assertIn('cédulas desde 2001', f['resumen'])

    def test_cedulas_denegadas_no_cuentan(self):
        p = '1111111DF1111A'
        ceds = [ced(p + f'{i:04d}XX', '2025-03-01', '2025-04-01', f'CHB0011112500{i}', estat='Denegada') for i in range(1, 6)]
        self.assertIsNone(una({p: ceds}))


class Certificados(unittest.TestCase):
    P = '8534806DF2983D'

    def test_nova_construccio_con_anyo_antiguo_es_obra_nueva(self):
        """Avenir 12: motivo «Nova construcció», año declarado 1950: no es una rehabilitación."""
        p = self.P
        certs = [cee(p + '0001MO', '2026-05-10', 'Nova construcció', 'Edificis acabats', '1950',
                     us="Bloc d'habitatges plurifamiliar", normativa='CTE 2019')]
        f = una({}, {p: certs})
        self.assertEqual(f['tipo'], 'Obra nueva terminada')
        self.assertEqual(f['hito'], 'Edificio nuevo terminado')
        self.assertIn('Motivo: Nova construcció', f['resumen'])

    def test_motivo_ambiguo_sin_rastro_del_edificio_anterior(self):
        p = self.P
        certs = [cee(p, '2025-05-10', 'Nova construcció o gran rehabilitació', 'Edificis acabats', '1960',
                     us="Bloc d'habitatges plurifamiliar")]
        f = una({}, {p: certs})
        self.assertEqual(f['tipo'], 'Obra nueva terminada')
        self.assertEqual(f['hito'], 'Edificio terminado (nueva construcción o gran rehabilitación)')

    def test_gran_rehabilitacion_con_edificio_previo(self):
        p = self.P
        certs = [cee(p + '0003XX', '2019-02-01', 'Lloguer', 'Edificis existents', '1960'),
                 cee(p, '2025-05-10', 'Nova construcció o gran rehabilitació', 'Edificis acabats', '1960',
                     us="Bloc d'habitatges plurifamiliar")]
        f = una({}, {p: certs})
        self.assertEqual(f['tipo'], 'Rehabilitación integral')
        self.assertEqual(f['hito'], 'Gran rehabilitación terminada')

    def test_ampliacion(self):
        p = self.P
        certs = [cee(p, '2025-05-10', 'Nova construcció - ampliació amb entitat jurídica independent', 'Edificis acabats', '1975',
                     us="Bloc d'habitatges plurifamiliar")]
        f = una({}, {p: certs})
        self.assertEqual(f['tipo'], 'Obra nueva terminada')
        self.assertEqual(f['hito'], 'Ampliación terminada')

    def test_compraventas_no_crean_ficha(self):
        p = self.P
        certs = [cee(p + f'00{i:02d}XX', '2025-05-10', 'Compravenda', 'Edificis existents', '1960', num=f'n{i}') for i in range(5)]
        self.assertIsNone(una({}, {p: certs}))


class Limpieza(unittest.TestCase):
    def test_plan_borra_solo_cat_que_ya_no_se_calculan(self):
        from radar_fuentes import limpiar_cataluna as l
        existentes = {'cat-A', 'cat-B', 'cat-C', 'cat-D', 'vlc-1', '12345'}
        borrar, ret = l.plan(existentes, {'cat-A', 'cat-X'}, {'cat-C'}, min_volcado=2, max_borrar=10)
        self.assertEqual(borrar, ['cat-B', 'cat-D'])
        self.assertEqual(ret, ['cat-C'])
        borrar, ret = l.plan(existentes, {'cat-A', 'cat-X'}, {'cat-C'}, 2, 10, incluir_seguidas=True)
        self.assertEqual(borrar, ['cat-B', 'cat-C', 'cat-D'])

    def test_plan_aborta_con_volcado_corto_o_borrado_excesivo(self):
        from radar_fuentes import limpiar_cataluna as l
        with self.assertRaises(ValueError):
            l.plan({'cat-A'}, {'cat-A'}, set(), min_volcado=2, max_borrar=10)
        with self.assertRaises(ValueError):
            l.plan({'cat-A', 'cat-B', 'cat-C'}, {'cat-X', 'cat-Y'}, set(), min_volcado=2, max_borrar=2)


class Local(unittest.TestCase):
    def test_ficheros_sin_columnas_nuevas_paran(self):
        import tempfile, os
        d = tempfile.mkdtemp()
        rec, hist, cee_f = (os.path.join(d, n) for n in ('r.csv', 'h.csv', 'c.csv'))
        open(rec, 'w').write('referencia_cadastral,data_solicitud\n9529409DF2892H0008ZA,2026-01-30\n')
        open(hist, 'w').write('referencia_cadastral,data_solicitud\n')
        open(cee_f, 'w').write('num_cas,referencia_cadastral,any_construccio,normativa_construcci\nx,9529409DF2892H,1900,Abans de 1979\n')
        with self.assertRaises(SystemExit):
            c.Local(rec, hist, cee_f)


if __name__ == '__main__':
    unittest.main()
