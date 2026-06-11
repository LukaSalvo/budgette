"""Insère des données de démonstration pour tester l'app."""
import sqlite3
from datetime import date, timedelta
import random
from app import init_db, DATABASE
from werkzeug.security import generate_password_hash

init_db()
conn = sqlite3.connect(DATABASE)
conn.row_factory = sqlite3.Row

conn.execute("DELETE FROM expenses WHERE user_id IN (SELECT id FROM users WHERE email='demo@budgette.fr')")
conn.execute("DELETE FROM users WHERE email='demo@budgette.fr'")
conn.execute("INSERT INTO users (username, email, password_hash, balance, currency) VALUES (?,?,?,?,?)",
             ('Demo', 'demo@budgette.fr', generate_password_hash('demo'), 2847.50, 'EUR'))
conn.commit()
uid = conn.execute("SELECT id FROM users WHERE email='demo@budgette.fr'").fetchone()['id']

EXPENSES_TEMPLATE = [
    ('Logement',    900,  'Loyer',            'expense'),
    ('Abonnements',  15,  'Netflix',           'expense'),
    ('Abonnements',  10,  'Spotify',           'expense'),
    ('Alimentation', 95,  'Courses semaine 1', 'expense'),
    ('Alimentation', 88,  'Courses semaine 2', 'expense'),
    ('Alimentation', 76,  'Courses semaine 3', 'expense'),
    ('Alimentation', 102, 'Courses semaine 4', 'expense'),
    ('Transport',    75,  'Navigo mensuel',    'expense'),
    ('Transport',    28,  'Essence',           'expense'),
    ('Restaurants',  45,  'Restaurant vendredi','expense'),
    ('Restaurants',  32,  'Déjeuner bureau',   'expense'),
    ('Loisirs',      60,  'Cinéma + sortie',   'expense'),
    ('Santé',        35,  'Pharmacie',         'expense'),
    ('Vêtements',    80,  'Nouvelle veste',    'expense'),
    ('Autre',      2800,  'Salaire',           'income'),
    ('Autre',       200,  'Remboursement ami', 'income'),
]

today = date.today()
for offset_months in range(5):
    day = today.replace(day=1) - timedelta(days=offset_months * 30)
    month_start = day.replace(day=1)
    for cat, amt, desc, typ in EXPENSES_TEMPLATE:
        noise = random.uniform(0.85, 1.15)
        final_amt = round(amt * noise, 2)
        delta_days = random.randint(0, 25)
        tx_date = (month_start + timedelta(days=delta_days)).isoformat()
        conn.execute(
            "INSERT INTO expenses (user_id, amount, category, description, date, type) VALUES (?,?,?,?,?,?)",
            (uid, final_amt, cat, desc, tx_date, typ)
        )

conn.commit()
conn.close()
print("Compte démo créé : demo@budgette.fr / demo")
print("5 mois de données insérées.")
