"""Kleine, automatische Schema-Anpassungen für eine bestehende SQLite-Datenbank.

Läuft bei jedem Start nach create_all und ist idempotent:
- fehlende Spalten werden ergänzt (ALTER TABLE ADD COLUMN)
- Spalten, die NOT NULL sind, im Modell aber optional, werden per Tabellen-Neuaufbau gelockert
"""
import logging

from sqlalchemy import inspect, text
from sqlmodel import SQLModel

log = logging.getLogger("cigarumo")


def _rebuild_table(conn, table) -> None:
    name = table.name
    old = f"{name}__old"
    cols = [r[1] for r in conn.execute(text(f'PRAGMA table_info("{name}")'))]
    new_cols = [c.name for c in table.columns]
    shared = [c for c in cols if c in new_cols]
    col_list = ", ".join(f'"{c}"' for c in shared)
    indexes = [r[0] for r in conn.execute(
        text("SELECT name FROM sqlite_master WHERE type='index' AND tbl_name=:t AND sql IS NOT NULL"), {"t": name})]
    conn.execute(text("PRAGMA foreign_keys=OFF"))
    for ix in indexes:
        conn.execute(text(f'DROP INDEX IF EXISTS "{ix}"'))
    conn.execute(text(f'ALTER TABLE "{name}" RENAME TO "{old}"'))
    table.create(conn)
    conn.execute(text(f'INSERT INTO "{name}" ({col_list}) SELECT {col_list} FROM "{old}"'))
    conn.execute(text(f'DROP TABLE "{old}"'))
    conn.execute(text("PRAGMA foreign_keys=ON"))
    log.info("Tabelle %s neu aufgebaut", name)


def migrate(engine) -> None:
    with engine.begin() as conn:
        insp = inspect(conn)
        for table in SQLModel.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            info = {r[1]: r for r in conn.execute(text(f'PRAGMA table_info("{table.name}")'))}
            # 1. fehlende Spalten ergänzen
            for col in table.columns:
                if col.name not in info and col.nullable and not col.primary_key:
                    ddl = col.type.compile(dialect=conn.dialect)
                    conn.execute(text(f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {ddl}'))
                    log.info("Spalte %s.%s ergänzt", table.name, col.name)
            # 2. NOT NULL lockern, wo das Modell jetzt optional ist
            info = {r[1]: r for r in conn.execute(text(f'PRAGMA table_info("{table.name}")'))}
            needs_rebuild = any(
                col.name in info and info[col.name][3] == 1 and col.nullable and not col.primary_key
                for col in table.columns
            )
            if needs_rebuild:
                _rebuild_table(conn, table)
