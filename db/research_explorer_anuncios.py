#!/usr/bin/env python3
"""Review recent Radar announcements without consuming the project lease or quota."""

import argparse
from datetime import date
import json
from pathlib import Path
from urllib.parse import urlparse
from uuid import uuid4

from psycopg2.extras import Json, RealDictCursor

from research_lease import connection

DAILY_LIMIT = 4
DATE_FIELDS = ('fecha_publicacion', 'fecha_fin', 'hecho_fecha')
TEXT_FIELDS = ('hito', 'fuente_url', 'extracto', 'nota')
TODAY = "date_trunc('day', now(), 'Europe/Madrid')"


def claim():
    with connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute('SELECT pg_advisory_xact_lock(17140003)')
        cur.execute(f'''SELECT count(*) FILTER (WHERE reservado_at >= {TODAY}) AS iniciados,
            coalesce(bool_or(vence_at > clock_timestamp()), false) AS ocupado FROM homes.anuncio_explorer_revision''')
        usage = cur.fetchone()
        if usage['iniciados'] >= DAILY_LIMIT or usage['ocupado']:
            return {'resultado': 'cupo_anuncios' if usage['iniciados'] >= DAILY_LIMIT else 'anuncios_ocupado'}
        cur.execute('SELECT homes.explorer_anuncios_encolar()')
        cur.execute(f'''SELECT a.id AS anuncio_id, a.titulo, a.descripcion, a.municipio_slug, a.expediente,
          a.url, a.clase, a.fecha_publicacion, a.fecha_fin, a.procedimiento, q.resultado AS revision_anterior,
          homes.explorer_anuncio_huella(a) AS source_hash, homes.explorer_anuncio_proyecto(a) AS proyecto_id
          FROM homes.anuncio_explorer_revision q JOIN homes.anuncio a ON a.id=q.anuncio_id
          JOIN homes.radar_anuncio r ON r.id='anu-' || a.id
          WHERE a.retirado_at IS NULL AND (q.reservado_at IS NULL OR q.reservado_at < {TODAY})
            AND q.fuente_revisada IS DISTINCT FROM homes.explorer_anuncio_huella(a)
          ORDER BY q.encolado_at, q.anuncio_id LIMIT 1 FOR NO KEY UPDATE OF q SKIP LOCKED''')
        item = cur.fetchone()
        if item is None:
            return {'resultado': 'sin_anuncios'}
        token = str(uuid4())
        cur.execute('''UPDATE homes.anuncio_explorer_revision SET token=%s, reservado_at=clock_timestamp(),
          vence_at=clock_timestamp()+interval '5 minutes' WHERE anuncio_id=%s''', (token, item['anuncio_id']))
        return {'resultado': 'anuncio_reservado', 'token': token, **item}


def validate(data):
    if not isinstance(data, dict) or data.keys() - set(DATE_FIELDS + TEXT_FIELDS):
        raise ValueError('El resultado debe usar los campos de fecha, evidencia y nota del anuncio')
    result = {}
    for key in DATE_FIELDS:
        value = data.get(key)
        if value is not None:
            if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
                raise ValueError(f'{key} debe usar YYYY-MM-DD')
            result[key] = value
    for key in TEXT_FIELDS:
        value = data.get(key)
        if value is not None:
            if not isinstance(value, str) or not value.strip() or len(value) > 2000:
                raise ValueError(f'{key} inválido')
            result[key] = value.strip()
    if any(key in result for key in DATE_FIELDS + ('hito',)):
        url = urlparse(result.get('fuente_url', ''))
        if url.scheme not in {'http', 'https'} or not url.netloc or not result.get('extracto'):
            raise ValueError('Las fechas y los hitos requieren URL oficial y extracto')
    elif not result.get('nota'):
        raise ValueError('Una revisión sin hallazgos debe guardar una nota')
    return result


def save(announcement, token, source_hash, data):
    evidence = validate(data)
    with connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute('''SELECT a.fecha_publicacion, a.fecha_fin, a.retirado_at, q.vence_at IS NULL AS completado,
          q.vence_at > clock_timestamp() AS activa, q.proyecto_id AS anterior, q.resultado,
          homes.explorer_anuncio_huella(a) AS source_hash, homes.explorer_anuncio_proyecto(a) AS proyecto_id
          FROM homes.anuncio_explorer_revision q JOIN homes.anuncio a ON a.id=q.anuncio_id
          JOIN homes.radar_anuncio r ON r.id='anu-' || a.id
          WHERE a.id=%s AND q.token=%s FOR NO KEY UPDATE OF a,q''', (announcement, token))
        current = cur.fetchone()
        if current and current['completado']:
            return {'resultado': 'anuncio_revisado', 'anuncio_id': announcement, 'proyecto_id': current['anterior'],
                    'fechas_anadidas': current['resultado'].get('fechas_anadidas', 0)}
        if not current or not current['activa'] or current['retirado_at'] or source_hash != current['source_hash']:
            raise ValueError('Reserva caducada o anuncio cambiado. Sigue pendiente si continúa vigente.')
        for field in ('fecha_publicacion', 'fecha_fin'):
            proposed = evidence.get(field)
            if proposed and current[field] and str(current[field]) != proposed:
                raise ValueError(f'{field} ya consta con otro valor; documenta el conflicto en la nota')
        publication = evidence.get('fecha_publicacion') or current['fecha_publicacion']
        deadline = evidence.get('fecha_fin') or current['fecha_fin']
        if publication and deadline and str(deadline) < str(publication):
            raise ValueError('La fecha de fin es anterior a la fecha de publicación')
        project = current['proyecto_id'] if evidence.get('hito') else None
        # Keep existing attributed dates on a repeat review unless the upstream value changed.
        previous = current['resultado'] or {}
        new_dates = 0
        for field in ('fecha_publicacion', 'fecha_fin'):
            if not current[field] and field in evidence:
                new_dates += 1
            if field not in evidence and previous.get(field) and str(current[field]) == previous[field]:
                evidence[field] = previous[field]
        # Keep each old date's original citation when a later review finds another fact.
        date_evidence = dict(previous.get('evidencia_fechas', {}))
        for field in ('fecha_publicacion', 'fecha_fin'):
            if field in data and data[field] is not None:
                date_evidence[field] = {key: evidence[key] for key in ('fuente_url', 'extracto')}
            if field not in evidence:
                date_evidence.pop(field, None)
        if date_evidence:
            evidence['evidencia_fechas'] = date_evidence
        evidence['fechas_anadidas'] = new_dates
        if new_dates:
            cur.execute('''UPDATE homes.anuncio SET fecha_publicacion=coalesce(fecha_publicacion,%s),
              fecha_fin=coalesce(fecha_fin,%s), updated_at=clock_timestamp() WHERE id=%s''',
                        (evidence.get('fecha_publicacion'), evidence.get('fecha_fin'), announcement))
            # Refresh the affected projection dates now. The normal Radar refresh keeps deriving
            # them from homes.anuncio, including its user-facing hito and visibility.
            cur.execute('''UPDATE homes.radar_anuncio r SET fecha_fin=a.fecha_fin,
              hito_fecha=CASE WHEN a.fecha_publicacion <= current_date THEN a.fecha_publicacion END
              FROM homes.anuncio a WHERE a.id=%s AND r.id='anu-' || a.id''', (announcement,))
        cur.execute('''UPDATE homes.anuncio_explorer_revision q SET resultado=%s, proyecto_id=%s,
          fuente_revisada=homes.explorer_anuncio_huella(a), revision_at=clock_timestamp(), vence_at=NULL
          FROM homes.anuncio a WHERE a.id=q.anuncio_id AND a.id=%s AND q.vence_at>clock_timestamp()
          RETURNING q.anuncio_id''', (Json(evidence), project, announcement))
        if cur.fetchone() is None:
            raise ValueError('Reserva caducada durante el guardado')
        projects = sorted({item for item in (current['anterior'], project) if item})
        if projects:
            cur.execute('SELECT homes.explorer_encolar(%s,16)', (projects,))
    return {'resultado': 'anuncio_revisado', 'anuncio_id': announcement, 'proyecto_id': project,
            'fechas_anadidas': new_dates}


def stats():
    with connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute('''SELECT count(*) AS pendientes FROM homes.anuncio_explorer_revision q
          JOIN homes.anuncio a ON a.id=q.anuncio_id JOIN homes.radar_anuncio r ON r.id='anu-' || a.id
          WHERE a.retirado_at IS NULL AND q.fuente_revisada IS DISTINCT FROM homes.explorer_anuncio_huella(a)''')
        result = dict(cur.fetchone())
        cur.execute('SELECT * FROM homes.cursor_explorer_anuncios_diarios ORDER BY dia DESC LIMIT 7')
        result['dias_con_revisiones'] = cur.fetchall()
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    commands.add_parser('claim')
    commands.add_parser('stats')
    submit = commands.add_parser('save')
    for option in ('anuncio', 'token', 'source-hash', 'file'):
        submit.add_argument('--' + option, required=True)
    args = parser.parse_args()
    if args.action == 'claim':
        result = claim()
    elif args.action == 'save':
        result = save(args.anuncio, args.token, args.source_hash, json.loads(Path(args.file).read_text(encoding='utf-8')))
    else:
        result = stats()
    print(json.dumps(result, default=str, ensure_ascii=False))


if __name__ == '__main__':
    main()
