#!/usr/bin/env python3
"""Importa un CSV exportado desde /admin/export.csv a Supabase PostgreSQL."""
import csv
import os
import sys


def main():
    dsn = os.environ.get('DATABASE_URL', '').strip()
    if not dsn:
        raise SystemExit('Falta DATABASE_URL. Configurala temporalmente en tu terminal.')
    if len(sys.argv) != 2:
        raise SystemExit('Uso: python migrar_csv_supabase.py marcaciones-cruz-roja.csv')
    path = sys.argv[1]
    try:
        import psycopg2
    except ImportError:
        raise SystemExit('Instalá dependencias: python -m pip install -r requirements.txt')

    total = 0
    with open(path, 'r', encoding='utf-8-sig', newline='') as file, psycopg2.connect(
        dsn, sslmode='require', connect_timeout=15
    ) as conn:
        cur = conn.cursor()
        reader = csv.DictReader(file)
        required = {
            'Codigo operario', 'Nombre', 'Apellido', 'Entrada celular', 'Zona entrada',
            'Entrada servidor UTC', 'Salida celular', 'Zona salida', 'Salida servidor UTC'
        }
        if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
            raise SystemExit('El archivo no tiene las columnas del CSV exportado por el panel Cruz Roja.')
        for row in reader:
            code = (row.get('Codigo operario') or '').strip().upper()
            name = (row.get('Nombre') or '').strip()
            surname = (row.get('Apellido') or '').strip()
            entry_utc = (row.get('Entrada servidor UTC') or '').strip()
            if not (code and name and surname and entry_utc):
                continue
            cur.execute(
                '''INSERT INTO public.operarios(codigo,nombre,apellido,creado_utc)
                   VALUES (%s,%s,%s,%s) ON CONFLICT (codigo) DO NOTHING''',
                (code, name, surname, entry_utc),
            )
            cur.execute(
                '''INSERT INTO public.turnos(codigo,entrada_utc,entrada_celular,entrada_zona,
                       salida_utc,salida_celular,salida_zona)
                   VALUES (%s,%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (codigo,entrada_utc) DO NOTHING''',
                (code, entry_utc, row.get('Entrada celular') or '', row.get('Zona entrada') or '',
                 row.get('Salida servidor UTC') or None, row.get('Salida celular') or None,
                 row.get('Zona salida') or None),
            )
            total += cur.rowcount
        cur.close()
    print(f'Importación finalizada. Filas nuevas importadas: {total}.')


if __name__ == '__main__':
    main()
