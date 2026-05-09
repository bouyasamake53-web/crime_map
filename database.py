import sqlite3
import os
# Utiliser le chemin Render (persistant uniquement pendant l'exécution)
DB_PATH = os.path.join(os.path.dirname(__file__), 'crimes.db')

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
import hashlib
from datetime import datetime

DB_PATH = os.path.join(os.path.dirname(__file__), 'crime_data.db')


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    c = conn.cursor()

    # Table admin
    c.execute('''
        CREATE TABLE IF NOT EXISTS admin (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Table crimes
    c.execute('''
        CREATE TABLE IF NOT EXISTS crimes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            type_crime TEXT NOT NULL,
            quartier TEXT NOT NULL,
            ville TEXT NOT NULL,
            pays TEXT NOT NULL,
            latitude REAL NOT NULL,
            longitude REAL NOT NULL,
            date_crime TEXT NOT NULL,
            heure_crime TEXT NOT NULL,
            gang TEXT,
            description TEXT,
            cluster_id INTEGER DEFAULT -1,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Table world_crimes (données mondiales)
    c.execute('''
        CREATE TABLE IF NOT EXISTS world_crimes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pays TEXT NOT NULL,
            continent TEXT NOT NULL,
            annee INTEGER NOT NULL,
            taux_homicide REAL,
            taux_vol REAL,
            taux_agression REAL,
            taux_trafic REAL,
            population INTEGER,
            indice_criminalite REAL,
            latitude REAL,
            longitude REAL
        )
    ''')

    conn.commit()

    # Admin par défaut
    admin_pw = hashlib.sha256('admin123'.encode()).hexdigest()
    try:
        c.execute("INSERT INTO admin (username, password) VALUES (?, ?)", ('admin', admin_pw))
        conn.commit()
    except sqlite3.IntegrityError:
        pass

    # Données mondiales de base
    _seed_world_data(c, conn)
    conn.close()


def _seed_world_data(c, conn):
    c.execute("SELECT COUNT(*) FROM world_crimes")
    if c.fetchone()[0] > 0:
        return

    data = [
        # (pays, continent, annee, homicide, vol, agression, trafic, population, indice, lat, lon)
        ('Brésil', 'Amérique du Sud', 2023, 22.4, 45.2, 38.1, 28.5, 215000000, 83.1, -14.2, -51.9),
        ('États-Unis', 'Amérique du Nord', 2023, 6.3, 24.8, 19.4, 15.2, 335000000, 46.7, 37.1, -95.7),
        ('Mexique', 'Amérique du Nord', 2023, 25.8, 38.4, 32.1, 35.6, 130000000, 76.2, 23.6, -102.6),
        ('France', 'Europe', 2023, 1.4, 18.2, 12.3, 8.9, 68000000, 32.4, 46.2, 2.2),
        ('Allemagne', 'Europe', 2023, 0.9, 14.1, 9.8, 6.2, 84000000, 28.1, 51.2, 10.5),
        ('Russie', 'Europe', 2023, 8.2, 22.6, 18.4, 19.8, 144000000, 58.4, 61.5, 105.3),
        ('Chine', 'Asie', 2023, 0.5, 12.3, 8.1, 11.2, 1400000000, 22.3, 35.9, 104.2),
        ('Inde', 'Asie', 2023, 3.1, 19.4, 14.2, 12.8, 1400000000, 44.5, 20.6, 78.9),
        ('Japon', 'Asie', 2023, 0.3, 8.2, 5.1, 4.3, 125000000, 14.2, 36.2, 138.3),
        ('Afrique du Sud', 'Afrique', 2023, 41.6, 52.3, 48.7, 38.2, 60000000, 76.9, -30.6, 22.9),
        ('Nigeria', 'Afrique', 2023, 34.5, 48.2, 42.1, 45.6, 220000000, 71.2, 9.1, 8.7),
        ('Maroc', 'Afrique', 2023, 1.8, 15.6, 11.2, 9.8, 37000000, 34.6, 31.8, -7.1),
        ('Australie', 'Océanie', 2023, 1.1, 16.3, 11.8, 7.4, 26000000, 30.2, -25.3, 133.8),
        ('Canada', 'Amérique du Nord', 2023, 2.3, 19.7, 14.5, 10.2, 39000000, 38.1, 56.1, -106.3),
        ('Argentine', 'Amérique du Sud', 2023, 5.1, 32.4, 26.8, 18.9, 46000000, 61.3, -38.4, -63.6),
        ('Venezuela', 'Amérique du Sud', 2023, 36.7, 54.1, 49.3, 41.2, 29000000, 83.7, 8.0, -66.6),
        ('Honduras', 'Amérique Centrale', 2023, 45.6, 58.3, 52.7, 48.1, 10000000, 87.6, 15.2, -86.2),
        ('Italie', 'Europe', 2023, 0.7, 13.8, 9.1, 7.3, 60000000, 29.4, 41.9, 12.6),
        ('Espagne', 'Europe', 2023, 0.8, 15.2, 10.3, 8.1, 47000000, 31.2, 40.5, -3.7),
        ('Royaume-Uni', 'Europe', 2023, 1.2, 16.9, 12.1, 9.4, 67000000, 33.8, 55.4, -3.4),
        ('Turquie', 'Asie', 2023, 4.2, 20.1, 15.6, 13.8, 85000000, 48.2, 38.9, 35.2),
        ('Égypte', 'Afrique', 2023, 3.8, 18.4, 13.9, 12.1, 104000000, 40.6, 26.8, 30.8),
        ('Kenya', 'Afrique', 2023, 5.6, 25.3, 19.8, 17.2, 55000000, 52.1, 0.0, 37.9),
        ('Colombie', 'Amérique du Sud', 2023, 28.1, 42.6, 37.4, 33.8, 51000000, 72.4, 4.6, -74.3),
        ('Pakistan', 'Asie', 2023, 7.8, 23.5, 18.2, 16.4, 230000000, 55.3, 30.4, 69.3),
    ]

    c.executemany('''
        INSERT INTO world_crimes 
        (pays, continent, annee, taux_homicide, taux_vol, taux_agression, taux_trafic, population, indice_criminalite, latitude, longitude)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', data)
    conn.commit()


# ─── Crimes locaux ────────────────────────────────────────────────────────────

def add_crime(type_crime, quartier, ville, pays, latitude, longitude,
              date_crime, heure_crime, gang='', description=''):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        INSERT INTO crimes (type_crime, quartier, ville, pays, latitude, longitude,
                            date_crime, heure_crime, gang, description)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', (type_crime, quartier, ville, pays, latitude, longitude,
          date_crime, heure_crime, gang, description))
    conn.commit()
    crime_id = c.lastrowid
    conn.close()
    return crime_id


def get_all_crimes():
    conn = get_db()
    crimes = conn.execute("SELECT * FROM crimes ORDER BY created_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in crimes]


def get_crime_by_id(crime_id):
    conn = get_db()
    crime = conn.execute("SELECT * FROM crimes WHERE id=?", (crime_id,)).fetchone()
    conn.close()
    return dict(crime) if crime else None


def update_crime_cluster(crime_id, cluster_id):
    conn = get_db()
    conn.execute("UPDATE crimes SET cluster_id=? WHERE id=?", (cluster_id, crime_id))
    conn.commit()
    conn.close()


def get_crimes_for_clustering():
    conn = get_db()
    rows = conn.execute("SELECT id, latitude, longitude, type_crime, heure_crime FROM crimes").fetchall()
    conn.close()
    return [dict(r) for r in rows]


# ─── Admin ────────────────────────────────────────────────────────────────────

def verify_admin(username, password):
    """Vérifie si le couple identifiant/mot de passe correspond à un admin autorisé"""
    
    # Vos identifiants et ceux de votre amie
    admins_autorises = {
        "BMF": "Kobalad",      # Remplace par ton username et mot de passe
        "Kadidia": "Kadidiazolie",       # Remplace par ceux de ton amie
         "Fatoumata": "Sidibe",     # Remplace par ceux de ton amie
    }
    
    # Vérification
    if username in admins_autorises and admins_autorises[username] == password:
        return True
    
    return False


# ─── World crimes ─────────────────────────────────────────────────────────────

def get_world_crimes():
    conn = get_db()
    rows = conn.execute("SELECT * FROM world_crimes ORDER BY indice_criminalite DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_world_crime_by_pays(pays):
    conn = get_db()
    row = conn.execute("SELECT * FROM world_crimes WHERE pays=?", (pays,)).fetchone()
    conn.close()
    return dict(row) if row else None


def get_stats():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM crimes").fetchone()[0]
    by_type = conn.execute("SELECT type_crime, COUNT(*) as n FROM crimes GROUP BY type_crime").fetchall()
    by_quartier = conn.execute("SELECT quartier, COUNT(*) as n FROM crimes GROUP BY quartier ORDER BY n DESC LIMIT 10").fetchall()
    conn.close()
    return {
        'total': total,
        'by_type': [dict(r) for r in by_type],
        'by_quartier': [dict(r) for r in by_quartier],
    }