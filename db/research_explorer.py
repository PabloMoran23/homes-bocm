#!/usr/bin/env python3
"""Process the live research queue from the existing Cursor Explorer automation."""

import argparse
from datetime import date
import json
from uuid import uuid4
from urllib.parse import urlparse

from psycopg2.extras import RealDictCursor

import research_asunto as regional
from research_lease import connection, maintain

MOTIVOS = {1: 'ficha', 2: 'documentos', 4: 'tramites', 8: 'publicaciones', 16: 'anuncios_radar'}
TRAMITES = {
    'anulacion', 'licencia_obra', 'obras_urb', 'proy_urb', 'gestion',
    'ap_definitiva', 'ap_provisional', 'ap_inicial', 'ambiental', 'inicio', 'ap_en_curso',
}


def claim(owner, ttl=600):
    if not owner or not owner.startswith('cursor:') or not 60 <= ttl <= 3600:
        raise ValueError('Se requiere owner cursor:… y ttl entre 60 y 3600 segundos')
    with connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute('SELECT pg_advisory_xact_lock(17140002)')
        cur.execute('SELECT count(*) AS n FROM homes.proyecto_investigacion_lease WHERE expires_at > clock_timestamp()')
        if cur.fetchone()['n'] >= regional.MAX_ACTIVE:
            return {'resultado': 'ocupado'}
        # Bound cleanup of identical snapshots so a bulk import cannot monopolize a run.
        for _ in range(10):
            cur.execute('''SELECT q.proyecto_id, q.motivos, q.fuente_revisada
              FROM homes.proyecto_explorer_pendiente q JOIN homes.proyecto p ON p.id=q.proyecto_id
              WHERE q.pendiente_desde IS NOT NULL AND NOT EXISTS (
                SELECT 1 FROM homes.proyecto_investigacion_lease l
                WHERE l.proyecto_id=p.id AND (l.expires_at > clock_timestamp() OR l.retry_after > clock_timestamp()))
              ORDER BY q.pendiente_desde, q.proyecto_id LIMIT 1 FOR NO KEY UPDATE OF p,q SKIP LOCKED''')
            candidate = cur.fetchone()
            if candidate is None:
                return {'resultado': 'sin_trabajo'}
            project = candidate['proyecto_id']
            cur.execute('''SELECT homes.explorer_huella(%s) AS source_hash,
              (SELECT investigacion_id FROM homes.proyecto_investigacion_actual WHERE proyecto_id=%s) AS anterior,
              EXISTS(SELECT 1 FROM homes.proyecto_investigacion_lease
                WHERE proyecto_id=%s AND (expires_at > clock_timestamp() OR retry_after > clock_timestamp())) AS busy''', (project, project, project))
            context = cur.fetchone()
            if context['busy']:
                return {'resultado': 'ocupado'}
            if context['source_hash'] == candidate['fuente_revisada']:
                mark_reviewed(cur, project, context['source_hash'])
                continue
            token = str(uuid4())
            regional.reserve(cur, project, owner, token, ttl)
            return {
                'resultado': 'reservado', 'proyecto_id': project, 'owner': owner, 'token': token,
                'tipo': 'alta' if context['anterior'] is None else 'actualizacion',
                'source_hash': context['source_hash'],
                'motivos': [label for bit, label in MOTIVOS.items() if candidate['motivos'] & bit],
            }
        return {'resultado': 'sin_cambios_en_fuentes'}


def lock_pending(cur, project, owner, source_hash):
    """Called with the project row locked and a live, validated lease."""
    if not owner or not owner.startswith('cursor:') or not source_hash:
        raise ValueError('Reserva Cursor y source_hash de Explorer obligatorios')
    cur.execute('''SELECT 1 FROM homes.proyecto_explorer_pendiente
        WHERE proyecto_id=%s AND pendiente_desde IS NOT NULL FOR UPDATE''', (project,))
    if not cur.fetchone():
        raise ValueError('El proyecto ya no tiene una revisión pendiente')
    cur.execute('''SELECT homes.explorer_huella(%s),
      (SELECT investigacion_id FROM homes.proyecto_investigacion_actual WHERE proyecto_id=%s)''', (project, project))
    current_hash, previous = cur.fetchone()
    if current_hash != source_hash:
        raise ValueError('Las fuentes cambiaron durante la investigación. El proyecto sigue pendiente.')
    return previous


def mark_reviewed(cur, project, source_hash):
    cur.execute('''UPDATE homes.proyecto_explorer_pendiente
      SET pendiente_desde=NULL, motivos=0, fuente_revisada=%s WHERE proyecto_id=%s''', (source_hash, project))


def unchanged(project, owner, token, source_hash):
    with connection() as conn, conn.cursor() as cur:
        cur.execute('SELECT id FROM homes.proyecto WHERE id=%s FOR NO KEY UPDATE', (project,))
        regional.require_lease(cur, project, owner, token)
        if lock_pending(cur, project, owner, source_hash) is None:
            raise ValueError('Un alta requiere una primera investigación, aunque sea parcial')
        mark_reviewed(cur, project, source_hash)
        regional.finish_lease(cur, project, owner, token)
    return {'resultado': 'sin_novedad_acreditada', 'proyecto_id': project, 'guardadas': 0}


def validate_facts(data):
    for fact in data.get('datos', []):
        if fact.get('hecho_fecha') is not None:
            day = date.fromisoformat(fact['hecho_fecha'])
            if day.isoformat() != fact['hecho_fecha']:
                raise ValueError('hecho_fecha debe usar YYYY-MM-DD')
        if fact.get('tramite') is not None and fact['tramite'] not in TRAMITES:
            raise ValueError('Código de trámite desconocido')
        if fact.get('hecho_fecha') is not None or fact.get('tramite') is not None:
            url = urlparse(fact.get('fuente_url') or '')
            if (fact['bloque'] not in {'cronologia', 'situacion'} or url.scheme not in {'http', 'https'}
                    or not url.netloc or not (fact.get('extracto') or '').strip()):
                raise ValueError('El hito estructurado requiere URL y extracto en cronología o situación')


def stats():
    with connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute('''SELECT count(*) AS guardadas_7d, count(DISTINCT i.proyecto_id) AS proyectos_7d,
          max(i.investigado_at) AS ultimo_guardado_7d FROM homes.proyecto_explorer_guardado g
          JOIN homes.proyecto_investigacion i ON i.id=g.investigacion_id
          WHERE i.investigado_at >= now() - interval '7 days' ''')
        result = dict(cur.fetchone())
        cur.execute('''SELECT count(*) AS pendientes, min(pendiente_desde) AS pendiente_mas_antiguo
          FROM homes.proyecto_explorer_pendiente WHERE pendiente_desde IS NOT NULL''')
        result.update(cur.fetchone())
        cur.execute('SELECT * FROM homes.cursor_explorer_guardados_diarios ORDER BY dia DESC LIMIT 7')
        result['dias_con_guardados'] = cur.fetchall()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    reserve = commands.add_parser('claim')
    reserve.add_argument('--owner', required=True)
    reserve.add_argument('--ttl', type=int, default=600)
    context = commands.add_parser('context')
    context.add_argument('--project', required=True)
    done = commands.add_parser('unchanged')
    for option in ('project', 'owner', 'token', 'source-hash'):
        done.add_argument('--' + option, required=True)
    defer = commands.add_parser('defer')
    for option in ('project', 'owner', 'token', 'reason'):
        defer.add_argument('--' + option, required=True)
    commands.add_parser('stats')
    args = parser.parse_args()
    if args.action == 'claim':
        result = claim(args.owner, args.ttl)
    elif args.action == 'context':
        result = regional.context(args.project, explorer=True)
    elif args.action == 'unchanged':
        result = unchanged(args.project, args.owner, args.token, args.source_hash)
    elif args.action == 'defer':
        maintain(args.project, args.owner, args.token, release=True, skip_reason=args.reason[:300])
        result = {'resultado': 'reintento_aplazado', 'proyecto_id': args.project, 'guardadas': 0}
    else:
        result = stats()
    print(json.dumps(result, default=str, ensure_ascii=False))


if __name__ == '__main__':
    main()
