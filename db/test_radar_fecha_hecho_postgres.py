"""Casos de la auditoría del 5-dic-2026 para homes.radar_fecha_hecho (fecha del hecho, no del documento).

Requiere un PostgreSQL aislado con homes.radar_fecha_dmy y homes.radar_fecha_hecho de
supabase/migrations/20261209050000_radar_ficha_fecha_cifras_etapa.sql cargadas:
TEST_RADAR_DB_URL=postgresql://... python3 -m unittest db/test_radar_fecha_hecho_postgres.py
"""
import os
import unittest

import psycopg2

CASOS = [
    # (valor, fuente_fecha, etiqueta, fuente (nombre y URL), fecha esperada)
    # Cita retrospectiva: un documento de 2026 que narra un decreto de 2020 (Tarifa).
    ('El Decreto de Alcaldía 1639/2020, de 7 de julio, ratificó el proyecto de reparcelación de la UE-1',
     '2026-04-29', 'Reparcelación', 'Ayuntamiento de Tarifa', '2020-07-07'),
    # La norma es el propio hecho (Llanera): se mantiene su fecha.
    ('La Ley 10/2001, de 5 de julio, del Plan Hidrológico Nacional, declaró de interés general la actuación',
     '2026-09-09', 'Declaración de interés general', 'CHC', '2001-07-05'),
    # Norma citada en un trámite: su fecha no es el hecho.
    ('El Decret legislatiu 1/2010, de 3 d’agost, regula', '2026-01-10', 'Aprovació', 'web', '2026-01-10'),
    ("Aprobat d'acord amb la Llei 3/2012, del 8 de febrer, el 3 de maig de 2025",
     '2025-05-20', 'Aprovació inicial', 'DOGC dogc.gencat.cat', '2025-05-20'),
    # Publicación del acuerdo (boletín) ≤ 120 días después: la fecha de la publicación (Boadilla).
    ('Aprobado inicialmente el 12 de junio de 2026', '2026-06-24', 'Aprobación inicial',
     'BOCM https://www.bocm.es/boletin/x', '2026-06-24'),
    # La fuente no es una publicación (sede): la fecha del acuerdo.
    ('Aprobado inicialmente el 12 de junio de 2026', '2026-06-24', 'Aprobación inicial',
     'Sede electrónica https://x.sedelectronica.es', '2026-06-12'),
    # «Pendiente de publicación» no es una publicación.
    ('Aprobado inicialmente el 12 de junio de 2026; pendiente de publicación en el BOCM', '2026-07-20',
     'Aprobación inicial', 'Ayuntamiento https://x.es', '2026-06-12'),
    # Números de expediente no son años.
    ('Exp. núm. 2019 relativo al plan', '2026-03-01', None, None, '2026-03-01'),
    ('Expediente 135/2021/00955 — Plan Especial PE.10.315', '2023-03-16', 'Expediente y figura', None, '2023-03-16'),
    # Solo años anteriores: cita retrospectiva sin fecha legible.
    ('Un convenio municipal suscrito en 2013 regula el uso de la pista', '2026-02-20', 'Uso de pista', None, None),
    # Apóstrofo tipográfico.
    ('El 29 de gener de 2021 la Comissió de Govern va aprovar inicialment el pla; acordades el 30 d’abril',
     '2021-02-05', 'Aprovació inicial', 'web', '2021-01-29'),
    # Mes y año con fuente del mes siguiente: la fuente, no el día 1.
    ('Las demoliciones iniciales comenzaron en abril de 2026', '2026-05-06', 'Inicio de trabajos', 'prensa', '2026-05-06'),
    # Sin números: la fuente.
    ('Aprobación inicial y sometimiento a información pública', '2026-08-24', 'Fase', None, '2026-08-24'),
]


class RadarFechaHecho(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        url = os.environ.get('TEST_RADAR_DB_URL')
        if not url:
            raise unittest.SkipTest('TEST_RADAR_DB_URL no definido')
        cls.conn = psycopg2.connect(url)
        cls.conn.autocommit = True

    @classmethod
    def tearDownClass(cls):
        cls.conn.close()

    def test_casos_auditoria(self):
        with self.conn.cursor() as cur:
            for valor, fuente, etiqueta, fuente_txt, esperado in CASOS:
                with self.subTest(valor=valor[:60]):
                    cur.execute('SELECT homes.radar_fecha_hecho(%s, %s, %s, %s)::text', (valor, fuente, etiqueta, fuente_txt))
                    self.assertEqual(cur.fetchone()[0], esperado)


if __name__ == '__main__':
    unittest.main()
