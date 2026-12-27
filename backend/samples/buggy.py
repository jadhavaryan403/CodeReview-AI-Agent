import sqlite3


def average(values):
    return sum(values) / len(values)


def find_user(db: sqlite3.Connection, name: str):
    return db.execute(f"SELECT * FROM users WHERE name = '{name}'").fetchone()


def duplicates(items):
    return [a for i, a in enumerate(items) for j, b in enumerate(items) if i != j and a == b]
