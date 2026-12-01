#!/usr/bin/env python3
"""Invitaciones de equipo, herencia de plan, panel y borrado de cuenta, contra
la base real, dentro de UNA transacción que siempre se deshace (ROLLBACK).

Crea usuarios ficticios (@example.test) que no llegan a guardarse. Si las
funciones de 20261203010000_radar_admin_privacidad.sql aún no están en la
base, aplica esa migración dentro de la misma transacción.

    npm run test:radar-db      # lee SUPABASE_DB_URL de ../.env
"""
import json
import os
import pathlib
import sys
import uuid

import psycopg2

ROOT = pathlib.Path(__file__).resolve().parents[2]
MIGRATION = ROOT / 'supabase/migrations/20261203010000_radar_admin_privacidad.sql'


def env_url():
    if os.environ.get('SUPABASE_DB_URL'):
        return os.environ['SUPABASE_DB_URL']
    for line in (ROOT / '.env').read_text().splitlines():
        if line.startswith('SUPABASE_DB_URL='):
            return line.split('=', 1)[1].strip().strip('"\'')
    sys.exit('Falta SUPABASE_DB_URL')


conn = psycopg2.connect(env_url())
cur = conn.cursor()


def one(sql, *args):
    cur.execute(sql, args)
    return cur.fetchone()[0]


def user(email, plan='gratis', estado='activa', sub=None):
    uid = str(uuid.uuid4())
    cur.execute("INSERT INTO auth.users (id, email, aud, role) VALUES (%s, %s, 'authenticated', 'authenticated')", (uid, email))
    one('SELECT public.radar_cuenta(%s, %s)', uid, email)
    cur.execute('UPDATE homes.radar_cuenta SET plan = %s, estado = %s, stripe_subscription_id = %s WHERE user_id = %s', (plan, estado, sub, uid))
    return uid


def invite(owner, email, seats=4):
    return one('SELECT public.radar_equipo_invitar(%s, %s, %s)', owner, email, seats)


def account(uid):
    return one('SELECT homes.radar_cuenta_json(c) FROM homes.radar_cuenta c WHERE user_id = %s', uid)


def expect_error(code, sql, *args):
    cur.execute('SAVEPOINT s')
    try:
        cur.execute(sql, args)
    except psycopg2.Error as error:
        cur.execute('ROLLBACK TO SAVEPOINT s')
        assert code in str(error), f'esperaba {code}, llegó {error}'
        return
    raise AssertionError(f'esperaba el error {code}')


try:
    cur.execute("SET LOCAL statement_timeout = '20s'")
    if not one("SELECT count(*) FROM pg_proc WHERE proname = 'radar_cuenta_borrar'"):
        cur.execute(MIGRATION.read_text())

    t = user('titular@example.test', 'equipo')
    a = user('ana@example.test')
    x = user('otro-titular@example.test', 'equipo')

    # ---- Invitaciones (radar_equipo_invitar).
    assert invite(t, 'Ana@Example.test ', 2) == 'ok', 'invita a una cuenta que ya existe'
    cur.execute('SELECT user_id, unido_at IS NOT NULL FROM homes.radar_equipo_miembro WHERE email = %s', ('ana@example.test',))
    assert cur.fetchone() == (a, True), 'una cuenta existente queda unida al momento'
    assert account(a)['equipo']['plan'] == 'equipo', 'el miembro ve el plan del titular'
    assert account(a)['equipo']['titularEmail'] == 'titular@example.test'
    assert invite(t, 'ana@example.test', 2) == 'repetido'
    assert invite(t, ' TITULAR@example.test', 2) == 'eres_tu'
    assert invite(t, 'nuevo@example.test', 2) == 'ok', 'invita a un correo sin cuenta'
    assert one("SELECT user_id IS NULL FROM homes.radar_equipo_miembro WHERE email = 'nuevo@example.test'"), 'queda pendiente'
    assert invite(t, 'tercero@example.test', 2) == 'lleno', 'las invitaciones pendientes ocupan plaza'
    assert invite(x, 'ana@example.test') == 'otro_equipo', 'una persona solo puede estar en un equipo'
    assert invite(a, 'alguien@example.test') == 'eres_miembro', 'un miembro no puede invitar'
    assert invite(x, 'titular@example.test') == 'otro_equipo', 'un titular con equipo no entra en otro'

    # La persona invitada se registra: al cargar su cuenta acepta la invitación.
    n = str(uuid.uuid4())
    cur.execute("INSERT INTO auth.users (id, email, aud, role) VALUES (%s, 'nuevo@example.test', 'authenticated', 'authenticated')", (n,))
    joined = one('SELECT public.radar_cuenta(%s, %s)', n, 'Nuevo@example.test')
    assert joined['equipo'] and joined['equipo']['plan'] == 'equipo', 'acepta la invitación al registrarse'
    team = one('SELECT public.radar_equipo(%s)', t)
    assert [m['joined'] for m in team] == [True, True]

    assert one('SELECT public.radar_equipo_quitar(%s, %s)', t, 'NUEVO@example.test') is True
    assert account(n)['equipo'] is None, 'al quitarle, pierde el plan del equipo'
    assert one('SELECT public.radar_equipo_salir(%s)', a) is True
    assert account(a)['equipo'] is None
    assert invite(t, 'ana@example.test', 2) == 'ok', 'puede volver a ser invitada'

    # ---- Panel interno.
    cuentas = {c['email']: c for c in one('SELECT public.radar_admin_cuentas()')}
    assert cuentas['titular@example.test']['miembros'] == [{'email': 'ana@example.test', 'joined': True}]
    assert cuentas['ana@example.test']['equipo']['titularEmail'] == 'titular@example.test'
    metricas = one('SELECT public.radar_admin_metricas()')
    assert metricas['equipos']['unidos'] >= 1 and metricas['cuentas']['total'] >= 4

    pago = user('paga@example.test', 'profesional', 'activa', 'sub_test_123')
    expect_error('tiene_suscripcion', "SELECT public.radar_admin_plan(%s, 'equipo', NULL, 'x')", pago)
    expect_error('fecha_pasada', "SELECT public.radar_admin_plan(%s, 'equipo', now() - interval '1 day', 'x')", n)
    given = one("SELECT public.radar_admin_plan(%s, 'equipo', now() + interval '30 days', 'cortesía')", n)
    assert given['plan'] == 'equipo' and given['estado'] == 'activa' and given['stripeSubscriptionId'] is None
    assert one("SELECT accion FROM homes.radar_admin_registro WHERE user_id = %s", n) == 'plan'
    # Una cortesía vencida vuelve a gratis; una suscripción de Stripe, no.
    cur.execute("UPDATE homes.radar_cuenta SET periodo_fin = now() - interval '1 hour' WHERE user_id IN (%s, %s)", (n, pago))
    one('SELECT homes.radar_cortesia_caducar()')
    assert account(n)['plan'] == 'gratis', 'cortesía vencida: gratis'
    assert account(pago)['plan'] == 'profesional', 'suscripción de Stripe: intacta'

    # ---- Descarga de datos.
    cur.execute("INSERT INTO homes.radar_busqueda (user_id, id, nombre, filtros) VALUES (%s, 'b1', 'Mi zona', '{}')", (t,))
    cur.execute("INSERT INTO homes.radar_seguimiento (user_id, proyecto_id, etapa, nota) VALUES (%s, 'p1', 'Investigar', 'nota')", (t,))
    data = one('SELECT public.radar_datos_exportar(%s)', t)
    assert data['cuenta']['email'] == 'titular@example.test' and 'baja_token' not in data['cuenta']
    assert data['busqueda'][0]['nombre'] == 'Mi zona' and 'user_id' not in data['busqueda'][0]
    assert data['seguimiento'][0]['nota'] == 'nota'
    assert data['equipo']['miembros'][0]['email'] == 'ana@example.test'
    assert data['acceso']['email'] == 'titular@example.test'
    assert one('SELECT public.radar_datos_exportar(%s)', str(uuid.uuid4())) is None

    # ---- Borrado.
    assert one('SELECT public.radar_cuenta_borrar(%s)', a) is True
    assert not one("SELECT count(*) FROM homes.radar_equipo_miembro WHERE email = 'ana@example.test'"), \
        'al borrar a un miembro no queda como invitación pendiente'
    assert invite(t, 'otra@example.test', 2) == 'ok'
    assert one('SELECT public.radar_cuenta_borrar(%s)', t) is True
    assert not one('SELECT count(*) FROM homes.radar_equipo_miembro WHERE titular_id = %s', t), 'el equipo del titular se borra'
    assert not one('SELECT count(*) FROM homes.radar_busqueda WHERE user_id = %s', t), 'sus búsquedas se borran'
    assert not one('SELECT count(*) FROM homes.radar_cuenta WHERE user_id = %s', t)
    assert one('SELECT public.radar_cuenta_borrar(%s)', t) is False

    print('Radar equipo (base): invitaciones, herencia, panel, cortesías, descarga y borrado verificados (todo deshecho).')
finally:
    conn.rollback()
    conn.close()
