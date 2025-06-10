import pyodbc
import sqlite3

# Προετοιμασία και μεταφορά της βάσης δεδομένων της Access σε SQLite
# Οδηγίες
# 1. Μεταφέρετε ένα αντίγραφο της βάσης δεδομένων της Access (katalogos.mdb) σε αυτόν τον φάκελο
# 2. Εκτελέστε το παρόν αρχείο, το οποίο διαβάζει από την Access και δημιουργεί τη νέα βάση δεδομένων και αντιγράφει τις εγγραφές.
# 3. Εάν ολοκληρωθεί η διαδικασία χωρίς προβλήματα, είστε έτοιμοι να τρέξετε τη web εφαρμογή του καταλόγου.
# Στο μέλλον, σε περίπτωση που η βάση δεδομένων της Access έχει νεότερα στοιχεία, διαγράψτε το αρχείο, katalogos.sqlite και
# επαναλάβετε τα βήματα 1 & 2.

# Connect to Access (Change path to your Access DB file)
access_conn = pyodbc.connect(r"DRIVER={Microsoft Access Driver (*.mdb)};DBQ=katalogos.mdb;")
access_cursor = access_conn.cursor()

# Connect to SQLite (Change path to your SQLite DB file)
sqlite_conn = sqlite3.connect('katalogos.sqlite')  # Or wherever you want to save the SQLite DB
sqlite_cursor = sqlite_conn.cursor()

# Create table in SQLite to match Access table
sqlite_cursor.execute('''
    CREATE TABLE katalogos (
        ID INTEGER PRIMARY KEY,
        antapokritis TEXT,
        arithmos TEXT,
        pliris_titlos TEXT,
        stratopedo TEXT,
        paratirisis TEXT
    )
''')

# Fetch data from Access table
access_cursor.execute("SELECT ID, antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis FROM katalogos")
rows = access_cursor.fetchall()

# Insert data into SQLite table
sqlite_cursor.executemany('''
    INSERT INTO katalogos (ID, antapokritis, arithmos, pliris_titlos, stratopedo, paratirisis)
    VALUES (?, ?, ?, ?, ?, ?)
''', rows)

# Commit and close
sqlite_conn.commit()
access_conn.close()
sqlite_conn.close()

print("Conversion from Access DB to SQLite completed!")
