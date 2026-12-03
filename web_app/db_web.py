"""SQLite exclusivo del portal web; no modifica el historial de Flet."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
import json
import sqlite3
import os

RAIZ = Path(__file__).resolve().parent.parent
BD = RAIZ / 'datos' / 'perfil_web.db'


@contextmanager
def conexion(db_path: Path | None = None):
    p = Path(db_path or os.getenv('PERFIL_WEB_DB', str(BD)))
    p.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(str(p), timeout=20)
    con.row_factory = sqlite3.Row
    try:
        con.execute('PRAGMA busy_timeout = 20000')
        yield con
        con.commit()
    except BaseException:
        con.rollback()
        raise
    finally:
        con.close()


def inicializar(db_path: Path | None = None):
    with conexion(db_path) as con:
        con.execute('''CREATE TABLE IF NOT EXISTS calculos_web (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            tipo TEXT NOT NULL CHECK (tipo IN ('via', 'red')),
            nombre TEXT NOT NULL,
            fecha TEXT NOT NULL,
            entrada_csv BLOB,
            parametros_json TEXT NOT NULL,
            resumen_json TEXT NOT NULL,
            archivos_zip BLOB NOT NULL
        )''')
        con.execute('CREATE INDEX IF NOT EXISTS ix_web_tipo_nombre ON calculos_web(tipo, nombre)')


def crear(tipo, nombre, entrada_csv, parametros, resumen, paquete, db_path: Path | None = None):
    with conexion(db_path) as con:
        cur = con.execute('''INSERT INTO calculos_web
            (tipo, nombre, fecha, entrada_csv, parametros_json, resumen_json, archivos_zip)
            VALUES (?, ?, ?, ?, ?, ?, ?)''',
            (tipo, nombre.strip(), datetime.now().isoformat(timespec='seconds'), entrada_csv,
             json.dumps(parametros, ensure_ascii=False), json.dumps(resumen, ensure_ascii=False), paquete))
        return int(cur.lastrowid)


def listar(nombre='', tipo='', db_path: Path | None = None):
    with conexion(db_path) as con:
        rows = con.execute('''SELECT id, tipo, nombre, fecha, resumen_json FROM calculos_web
            WHERE nombre LIKE ? AND (? = '' OR tipo = ?)
            ORDER BY id DESC LIMIT 200''', (f'%{nombre}%', tipo, tipo)).fetchall()
    return [dict(id=r['id'], tipo=r['tipo'], nombre=r['nombre'], fecha=r['fecha'],
                 resumen=json.loads(r['resumen_json'])) for r in rows]


def obtener(id_calculo, db_path: Path | None = None):
    with conexion(db_path) as con:
        r = con.execute('SELECT * FROM calculos_web WHERE id = ?', (id_calculo,)).fetchone()
    if r is None:
        return None
    d = dict(r)
    d['parametros'] = json.loads(d.pop('parametros_json'))
    d['resumen'] = json.loads(d.pop('resumen_json'))
    return d


def actualizar(id_calculo, nombre, parametros, resumen, paquete, db_path: Path | None = None):
    with conexion(db_path) as con:
        cur = con.execute('''UPDATE calculos_web SET nombre=?, fecha=?, parametros_json=?,
            resumen_json=?, archivos_zip=? WHERE id=?''',
            (nombre.strip(), datetime.now().isoformat(timespec='seconds'),
             json.dumps(parametros, ensure_ascii=False), json.dumps(resumen, ensure_ascii=False),
             paquete, id_calculo))
        return cur.rowcount > 0


def eliminar(id_calculo, db_path: Path | None = None):
    with conexion(db_path) as con:
        cur = con.execute('DELETE FROM calculos_web WHERE id=?', (id_calculo,))
        return cur.rowcount > 0
