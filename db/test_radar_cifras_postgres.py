"""Casos de la auditoría del 5-dic-2026 para homes.radar_cifra_motivo.

Requiere un PostgreSQL aislado con las partes 1-2 de
supabase/migrations/20261209050000_radar_ficha_fecha_cifras_etapa.sql (radar_cifra_motivo y radar_cifra_m2) cargadas:
TEST_RADAR_DB_URL=postgresql://... python3 -m unittest db/test_radar_cifras_postgres.py
"""
import os
import unittest

import psycopg2

CASOS = [
    # (campo, clave, valor_numero, unidad, etiqueta, valor, motivo esperado)
    ('superficie', 'sup_total_m2', 1239753.9, 'eur', 'Presupuesto de licitación de las obras en 2022',
     '1.239.753,90 euros, importe histórico del contrato', 'unidad no es superficie'),
    ('superficie', 'sup_total_m2', 11800000, 'eur', 'Inversión total prevista', '11,8 millones de euros',
     'unidad no es superficie'),
    ('superficie', 'sup_total_m2', 3354, 'm2', 'Edificabilidad total de la parcela según medición publicada',
     '3.354 m²', 'es techo o construida, no suelo'),
    ('superficie', 'sup_total_m2', 13082, 'm2', 'Superficie catastral de la parcela',
     '13.082 m² según Catastro', 'existente o catastral'),
    ('superficie', 'sup_total_m2', 33.3, 'ha', 'Superficie del sector', '33,3 hectáreas', None),
    ('superficie', 'sup_total_m2', 4.6, 'km', 'Longitud', '4,6 km', 'unidad no es superficie'),
    ('superficie', 'sup_total_m2', 213929831, 'm2', 'Superficie del término municipal', '213.929.831 m²',
     'fuera de rango'),
    ('superficie', 'sup_total_m2', 2500000, 'm2', 'Superficie del sector', '2,5 millones de metros cuadrados', None),
    ('edificabilidad', None, 3409.04, 'm2', 'Edificabilidad de cesión del 10 %',
     '3.409,04 m² de edificabilidad correspondientes al 10 %', 'parte (cesión, ampliación, transferencia)'),
    ('edificabilidad', None, 2000, 'm2', 'Edificabilidad transferida', '2.000 m² de techo edificable desde C-5 a B-6',
     'parte (cesión, ampliación, transferencia)'),
    ('edificabilidad', None, 0.75, 'm2', 'Edificabilidad bruta del sector', '0,75 m² de techo por cada m² de suelo',
     'coeficiente, no m²'),
    ('edificabilidad', None, 33047.6, 'm2', 'Edificabilidad del Plan Parcial de 2008',
     '33.047,60 m²t en la ordenación anterior', 'cifra histórica o anulada'),
    ('edificabilidad', 'sup_edificable_m2', 2533.54, 'm2', 'Edificabilidad residencial', '2.533,54 m² edificables', None),
    ('viviendas', 'num_viviendas', 4, 'viviendas', 'Viviendas previstas en el diagnóstico del Avance',
     '4 viviendas en la ficha de la UA-5 del Avance; no son viviendas nuevas atribuidas a esta modificación.',
     'otro ámbito (lo dice el dato)'),
    ('viviendas', 'num_viviendas', 165, 'viviendas', 'Viviendas previstas en el Plan Parcial de 2008',
     '165 viviendas potenciales en la ordenación anterior', 'cifra histórica o anulada'),
    # revisión de radar-ficha-integrada: salvedades que ocultaban superficies buenas, techo en catalán
    ('superficie', 'sup_total_m2', 7651.04, 'm2', 'Superficie del ámbito',
     '7.651,04 m² según la ficha de gestión de la U.A. 6; la ficha territorial de la unidad original la redondea a 7.651 m².', None),
    ('superficie', 'sup_total_m2', 50175, 'm2', 'Superficie de la ampliación', '50.175 m²', None),
    ('superficie', 'sup_total_m2', 81976.46, 'm2', 'Superficie de las cocheras tras la ampliación prevista',
     'De 47.912 m² a 81.976,46 m², según la comunicación municipal', None),
    ('superficie', 'sup_total_m2', 8700, 'm2', 'Sostre edificable màxim', '8.700 m²', 'es techo o construida, no suelo'),
    ('superficie', 'sup_total_m2', 886, 'm2', 'Superficie de la parcela original', '886 m²', 'cifra histórica o anulada'),
    ('edificabilidad', None, 1885.69, 'm2', 'Incremento de edificabilidad', '1.885,69 m²', 'parte (cesión, ampliación, transferencia)'),
    ('viviendas', 'num_viviendas', 741, 'viviendas', 'Viviendas', 'Hasta 741', None),
    ('viviendas', 'num_viviendas', 2220, 'viviendas', 'Capacidad teórica de viviendas',
     '2.220 viviendas estimadas por el plan; no acredita viviendas construidas.', None),
]


@unittest.skipUnless(os.getenv('TEST_RADAR_DB_URL'), 'requires isolated PostgreSQL')
class RadarCifraMotivo(unittest.TestCase):
    def test_casos_auditoria(self):
        with psycopg2.connect(os.environ['TEST_RADAR_DB_URL']) as conn, conn.cursor() as cur:
            for campo, clave, num, unidad, etiqueta, valor, esperado in CASOS:
                cur.execute('SELECT homes.radar_cifra_motivo(%s,%s,%s,%s,%s,%s)',
                            (campo, clave, num, unidad, etiqueta, valor))
                with self.subTest(etiqueta=etiqueta):
                    self.assertEqual(cur.fetchone()[0], esperado)

    def test_hectareas_a_m2(self):
        with psycopg2.connect(os.environ['TEST_RADAR_DB_URL']) as conn, conn.cursor() as cur:
            cur.execute("SELECT homes.radar_cifra_m2(33.3,'ha'), homes.radar_cifra_m2(1912.03,'m²')")
            self.assertEqual(cur.fetchone(), (333000.0, 1912.03))


if __name__ == '__main__':
    unittest.main()
