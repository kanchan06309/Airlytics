import os, sqlite3
from pathlib import Path
DB_PATH = Path(os.getenv('AIRLYTICS_DB', Path(__file__).resolve().parent / 'data' / 'airlytics.db'))
DB_PATH.parent.mkdir(parents=True, exist_ok=True)
def connect():
    con=sqlite3.connect(DB_PATH); con.row_factory=sqlite3.Row; return con
def init_db():
    with connect() as con:
        con.execute('''CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT DEFAULT CURRENT_TIMESTAMP)''')
        con.execute('''CREATE TABLE IF NOT EXISTS fare_observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, source TEXT NOT NULL, origin TEXT NOT NULL,
            destination TEXT NOT NULL, airline TEXT, flight_number TEXT, departure_at TEXT,
            return_at TEXT, observed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            price REAL NOT NULL, currency TEXT NOT NULL DEFAULT 'INR', duration TEXT,
            stops INTEGER DEFAULT 0, raw_offer_id TEXT
        )''')
        con.execute('''CREATE TABLE IF NOT EXISTS route_weights (
            origin TEXT NOT NULL, destination TEXT NOT NULL, weight_pct REAL NOT NULL,
            PRIMARY KEY(origin,destination))''')
        con.execute('''CREATE TABLE IF NOT EXISTS cpi_observations (
            id INTEGER PRIMARY KEY AUTOINCREMENT, month TEXT NOT NULL, sector TEXT NOT NULL,
            item_code TEXT NOT NULL, item_name TEXT NOT NULL, index_value REAL NOT NULL,
            weight_pct REAL NOT NULL DEFAULT 0, source TEXT DEFAULT 'MoSPI CSV import',
            inflation_pct REAL, base_year INTEGER, series TEXT, state TEXT, division TEXT,
            item_group TEXT, item_class TEXT, sub_class TEXT, imputation TEXT,
            UNIQUE(month,sector,item_code))''')
        # Backward-compatible migrations for databases created by earlier versions.
        existing = {row['name'] for row in con.execute('PRAGMA table_info(cpi_observations)').fetchall()}
        migrations = {'inflation_pct':'REAL','base_year':'INTEGER','series':'TEXT','state':'TEXT',
                      'division':'TEXT','item_group':'TEXT','item_class':'TEXT','sub_class':'TEXT','imputation':'TEXT'}
        for column, sql_type in migrations.items():
            if column not in existing:
                con.execute(f'ALTER TABLE cpi_observations ADD COLUMN {column} {sql_type}')
