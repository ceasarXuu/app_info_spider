import sqlite3
import datetime
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), 'data', 'app_spider.db')

class DB:
    def __init__(self, db_path=DB_PATH):
        self.db_path = db_path
        self._ensure_data_dir()
        self.conn = sqlite3.connect(self.db_path)
        self.conn.row_factory = sqlite3.Row
        self._init_tables()

    def _ensure_data_dir(self):
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

    def _init_tables(self):
        cursor = self.conn.cursor()
        
        # 1. Apps Table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS apps (
            store TEXT NOT NULL,
            app_id TEXT NOT NULL,
            bundle_id TEXT,
            last_seen_at DATETIME,
            PRIMARY KEY (store, app_id)
        )
        ''')

        # 2. Localizations Table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS app_localizations (
            store TEXT NOT NULL,
            app_id TEXT NOT NULL,
            country TEXT NOT NULL,
            name_localized TEXT,
            pulled_at DATETIME,
            PRIMARY KEY (store, app_id, country)
        )
        ''')

        # 3. Icons Table
        cursor.execute('''
        CREATE TABLE IF NOT EXISTS app_icons (
            store TEXT NOT NULL,
            app_id TEXT NOT NULL,
            country TEXT NOT NULL, 
            icon_url TEXT,
            icon_hash TEXT,
            pulled_at DATETIME,
            PRIMARY KEY (store, app_id, country)
        )
        ''')
        
        self.conn.commit()

    def upsert_app(self, store, app_id, bundle_id=None):
        now = datetime.datetime.now().isoformat()
        cursor = self.conn.cursor()
        
        # Check column existence migration (simple hack for dev)
        try:
            cursor.execute("SELECT bundle_id FROM apps LIMIT 1")
        except:
             cursor.execute("ALTER TABLE apps ADD COLUMN bundle_id TEXT")
             self.conn.commit()

        cursor.execute('''
        INSERT INTO apps (store, app_id, bundle_id, last_seen_at)
        VALUES (?, ?, ?, ?)
        ON CONFLICT(store, app_id) DO UPDATE SET
            last_seen_at = excluded.last_seen_at,
            bundle_id = COALESCE(excluded.bundle_id, apps.bundle_id)
        ''', (store, app_id, bundle_id, now))
        self.conn.commit()

    def upsert_localization(self, store, app_id, country, name):
        now = datetime.datetime.now().isoformat()
        cursor = self.conn.cursor()
        cursor.execute('''
        INSERT INTO app_localizations (store, app_id, country, name_localized, pulled_at)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(store, app_id, country) DO UPDATE SET
            name_localized = excluded.name_localized,
            pulled_at = excluded.pulled_at
        ''', (store, app_id, country, name, now))
        self.conn.commit()

    def upsert_icon(self, store, app_id, country, icon_url, icon_hash):
        now = datetime.datetime.now().isoformat()
        cursor = self.conn.cursor()
        cursor.execute('''
        INSERT INTO app_icons (store, app_id, country, icon_url, icon_hash, pulled_at)
        VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(store, app_id, country) DO UPDATE SET
            icon_url = excluded.icon_url,
            icon_hash = excluded.icon_hash,
            pulled_at = excluded.pulled_at
        ''', (store, app_id, country, icon_url, icon_hash, now))
        self.conn.commit()

    def get_existing_icon_hash(self, store, app_id, country):
        cursor = self.conn.cursor()
        cursor.execute('SELECT icon_hash FROM app_icons WHERE store=? AND app_id=? AND country=?', (store, app_id, country))
        row = cursor.fetchone()
        return row['icon_hash'] if row else None

    def close(self):
        self.conn.close()

if __name__ == '__main__':
    # Initialize DB for testing
    db = DB()
    print(f"Database initialized at {DB_PATH}")
    db.close()
