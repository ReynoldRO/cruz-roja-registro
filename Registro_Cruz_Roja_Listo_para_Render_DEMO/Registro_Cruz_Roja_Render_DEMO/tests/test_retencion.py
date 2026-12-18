import datetime as dt
import importlib.util
import os
from pathlib import Path
import sqlite3
import tempfile
import unittest

TEMP = tempfile.TemporaryDirectory()
os.environ["INSTANCE_DIR"] = TEMP.name
MODULE_PATH = Path(__file__).resolve().parents[1] / "main.py"
SPEC = importlib.util.spec_from_file_location("cruz_roja_main_retencion_test", MODULE_PATH)
app = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(app)


class LimpiezaMensualTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app.init_db()

    def setUp(self):
        with app.db() as conn:
            conn.execute("DELETE FROM turnos")
            conn.execute("DELETE FROM operarios")
            conn.execute("DELETE FROM limpiezas_mensuales")

            conn.executemany(
                "INSERT INTO operarios(codigo,nombre,apellido,creado_utc) VALUES(?,?,?,?)",
                [
                    ("OP-OLD", "Ana", "Vieja", "2026-10-01T00:00:00+00:00"),
                    ("OP-CURRENT", "Luis", "Actual", "2026-12-01T00:00:00+00:00"),
                    ("OP-OPEN", "Marta", "Abierta", "2026-11-01T00:00:00+00:00"),
                ],
            )
            conn.execute(
                """INSERT INTO turnos(codigo,entrada_utc,entrada_celular,entrada_zona,
                   salida_utc,salida_celular,salida_zona)
                   VALUES(?,?,?,?,?,?,?)""",
                ("OP-OLD", "2026-10-10T14:00:00+00:00", "2026-10-10T08:00:00-06:00",
                 "America/Costa_Rica", "2026-10-10T22:00:00+00:00", "2026-10-10T16:00:00-06:00",
                 "America/Costa_Rica"),
            )
            conn.execute(
                """INSERT INTO turnos(codigo,entrada_utc,entrada_celular,entrada_zona,
                   salida_utc,salida_celular,salida_zona)
                   VALUES(?,?,?,?,?,?,?)""",
                ("OP-CURRENT", "2026-12-02T14:00:00+00:00", "2026-12-02T08:00:00-06:00",
                 "America/Costa_Rica", "2026-12-02T22:00:00+00:00", "2026-12-02T16:00:00-06:00",
                 "America/Costa_Rica"),
            )
            conn.execute(
                """INSERT INTO turnos(codigo,entrada_utc,entrada_celular,entrada_zona)
                   VALUES(?,?,?,?)""",
                ("OP-OPEN", "2026-11-30T14:00:00+00:00", "2026-11-30T08:00:00-06:00",
                 "America/Costa_Rica"),
            )

    def test_no_limpia_antes_del_dia_cuatro(self):
        before = dt.datetime(2026, 12, 3, 23, 59, tzinfo=app.TZ_LOCAL)
        self.assertEqual(app.limpiar_marcaciones_antiguas(now=before), 0)
        with app.db() as conn:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM turnos").fetchone()[0], 3)

    def test_el_dia_cuatro_elimina_solo_turnos_cerrados_anteriores(self):
        when = dt.datetime(2026, 12, 4, 0, 0, tzinfo=app.TZ_LOCAL)
        deleted = app.limpiar_marcaciones_antiguas(now=when)
        self.assertEqual(deleted, 1)
        with app.db() as conn:
            codes = {r[0] for r in conn.execute("SELECT codigo FROM turnos").fetchall()}
            self.assertEqual(codes, {"OP-CURRENT", "OP-OPEN"})
            people = {r[0] for r in conn.execute("SELECT codigo FROM operarios").fetchall()}
            self.assertEqual(people, {"OP-OLD", "OP-CURRENT", "OP-OPEN"})
            self.assertEqual(
                conn.execute("SELECT COUNT(*) FROM limpiezas_mensuales WHERE mes='2026-12'").fetchone()[0],
                1,
            )
        # La limpieza no vuelve a ejecutarse dos veces en el mismo mes.
        self.assertEqual(app.limpiar_marcaciones_antiguas(now=when), 0)

    def test_recupera_limpieza_si_el_servidor_arranca_despues_del_dia_cuatro(self):
        when = dt.datetime(2026, 12, 8, 10, 0, tzinfo=app.TZ_LOCAL)
        self.assertEqual(app.limpiar_marcaciones_antiguas(now=when), 1)


if __name__ == "__main__":
    unittest.main()
