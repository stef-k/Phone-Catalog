import sqlite3
import csv

# Εξαγωγή της βάσης δεδομένων SQLite της WEB εφαρμογής σε μορφή CSV, η οποία μπορεί να εισαχθεί στην Access.
# Οδηγίες:
# 1. Εκτελέστε αυτό το αρχείο κώδικα.
# 2. Με την επιτυχημένη ολοκλήρωση της εκτέλεσης, θα παραχθεί το αρχείο katalogos.csv
# 3. Ακολουθήστε τις παρακάτω οδηγίες για εισαγωγή στην Access.
# ΠΡΟΣΟΧΗ! η desktop εφαρμογή του καταλόγου λειτουργεί μόνο με mdb τύπου αρχείο,
# το οποίο πρέπει να έχει ονομασία katalogos.mdb
# Open Access, create or open a .mdb
# Go to External Data > Text File.
# Select katalogos.csv.
# Choose Import the source data into a new table.
# Click through the wizard, making sure:
# Delimiter is comma.
# First row contains column names.
# Data types are correct (especially for ID → number), τα υπόλοιπα πεδία είναι κείμενο (text)
# Click Finish.

# Connect to SQLite database
conn = sqlite3.connect('katalogos.sqlite')
cursor = conn.cursor()

# Fetch all data
cursor.execute("SELECT ID, antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis FROM katalogos")
rows = cursor.fetchall()

# Write to CSV
with open('katalogos.csv', mode='w', newline='', encoding='utf-8') as file:
    writer = csv.writer(file)
    # Write header
    writer.writerow(['ID', 'antapokritis', 'arithmos', 'pliris_titlos', 'stratopedo', 'paratirisis'])
    # Write data
    writer.writerows(rows)

conn.close()
print("Export completed! CSV saved as katalogos.csv")
