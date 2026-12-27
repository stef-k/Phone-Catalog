# AccessMigration · Μεταφορά από Access

## Ελληνικά

Η μετατροπή δημιουργεί ένα αρχείο SQLite για εισαγωγή στον νέο κατάλογο.
Για τις πλήρεις οδηγίες μεταφοράς ανοίξτε το `Help.html` στον φάκελο
`Katalogos` του αρχικού πακέτου. Σταματήστε πρώτα τον παλιό κατάλογο.
Δεν απαιτούνται εγκατάσταση Python ή Office, σύνδεση στο δίκτυο ή
δικαιώματα διαχειριστή.
Το αρχικό MDB παραγωγής δεν έχει δοκιμαστεί. Κάντε πρώτα πρόβα με αντίγραφο.

1. Σε υποστηριζόμενα Windows x64 με υποστήριξη εφαρμογών x86 ανοίξτε
   `%windir%\SysWOW64\odbcad32.exe`. Στην καρτέλα οδηγών ελέγξτε ότι
   υπάρχει ακριβώς ο **Microsoft Access Driver (*.mdb)** (Jet 32 bit).
   Αν λείπει, χρησιμοποιήστε άλλον συμβατό υπολογιστή. Μην εγκαταστήσετε
   οδηγούς στον παλιό υπολογιστή. Ο ACE δεν υποκαθιστά τον Jet.
   Παλιά Windows και συστήματα 32 bit δεν έχουν επαληθευτεί.
2. Σταματήστε εφαρμογές και προγραμματισμένες εργασίες που γράφουν στη
   βάση. Κρατήστε χωριστό αντίγραφο ασφαλείας και ανέπαφο το πρωτότυπο.
   Απαιτείται αυτόνομο MDB χωρίς κωδικό, με τοπικό πίνακα `katalogos`.
   Αποκλείονται συνδεδεμένοι πίνακες και ερωτήματα.
3. Αντιγράψτε ολόκληρο τον φάκελο `migration` σε νέο ιδιωτικό, εγγράψιμο
   τοπικό φάκελο. Τοποθετήστε εκεί **αντίγραφο** της κλειστής βάσης με
   όνομα `katalogos.mdb`. Κάντε διπλό κλικ στο `AccessMigration.exe`.
   Διαβάστε το αποτέλεσμα πριν πατήσετε Enter. Η έξοδος 0 δηλώνει επιτυχία.
   Για έξοδο 2 σταματήστε. Σε ανακατεύθυνση εισόδου
   το πρόγραμμα τερματίζει χωρίς αναμονή. Αν ο Jet δεν ανοίγει το MDB,
   δοκιμάστε νέο ιδιωτικό φάκελο με σύντομη διαδρομή με λατινικά γράμματα.
4. Το εργαλείο δουλεύει σε δεύτερο αντίγραφο. Δημιουργεί το τελικό
   `katalogos.sqlite` δίπλα στο πρόγραμμα μόνο μετά από έλεγχο της δομής,
   του πλήθους, όλων των ID και των τιμών κάθε πεδίου έναντι του Jet.
   Και οι δύο αναγνώσεις μπορεί να έχουν το ίδιο σφάλμα αποκωδικοποίησης.
5. Μετά από **κάθε** επιτυχή μετατροπή χρησιμοποιήστε το SQLite μόνο ως
   πηγή εισαγωγής. Σε νέο ιδιωτικό κατάλογο με πρόσβαση μόνο από
   `127.0.0.1` ολοκληρώστε την πρώτη εκκίνηση με `y` ή `yes`, ορίστε
   κωδικό και σταματήστε τον διακομιστή. Εκτελέστε τις παρακάτω εντολές
   από τον φάκελο του νέου προγράμματος αλλάζοντας τις απόλυτες διαδρομές.
   Ποτέ μην αντικαταστήσετε τη διαχειριζόμενη βάση.
6. Χωρίς νέες εγγραφές ή άλλους χρήστες, συγκρίνετε το πλήθος και
   ενδεικτικές εγγραφές με την παλιά εφαρμογή. Συνδεθείτε ως διαχειριστής
   και ανοίξτε `/edit/<id>` για γνωστά ID ή αναζητήστε όνομα ή τηλέφωνο
   και επιλέξτε **Ενημέρωση**. Ελέγξτε ελληνικά, τόνους, αρχικά μηδενικά
   και πολυγραμμικές παρατηρήσεις **χωρίς αποθήκευση**. Σε διαφορά σταματήστε.
   Επαληθεύστε και το αντίγραφο ασφαλείας πριν δώσετε πρόσβαση.

Σε αποτυχία ή διακοπή κρατήστε τα αρχεία. Ελέγξτε τυχόν αποτέλεσμα και
υπολείμματα στον ιδιωτικό υποφάκελο πριν δοκιμάσετε σε νέο φάκελο. Αν
συνεχίστηκαν οι αλλαγές μετά την πρόβα, παγώστε τις ξανά και επαναλάβετε
όλα τα βήματα από νέο αντίγραφο. Επιτρέψτε αλλαγές σε ένα μόνο σύστημα.
Πριν από νέες αλλαγές, για επιστροφή σταματήστε το νέο σύστημα και ανοίξτε
το παλιό. Μετά από αλλαγές, κρατήστε και τις δύο βάσεις και συμφωνήστε
και επαληθεύστε όλες τις αλλαγές πριν ανοίξετε ξανά το παλιό σύστημα.

## PowerShell · Παράδειγμα / Example

```powershell
.\Katalogos.exe --data-dir "C:\Private\New"
# Stop the server / Σταματήστε τον διακομιστή
.\Katalogos.exe --import-sqlite "C:\Private\migration\katalogos.sqlite" --data-dir "C:\Private\New"
# Continue only on exit 0 / Συνεχίστε μόνο με κωδικό 0
.\Katalogos.exe --data-dir "C:\Private\New"
```

## English

The converter creates a SQLite file for import into the new catalog.
For the full transfer instructions, open `Help.html` in the original
`Katalogos` package folder. Stop the old catalog and work on a copy.
No Python or Office installation, network or elevation is needed.
Production MDB compatibility is unverified. Rehearse first.

1. On supported Windows x64 with x86 applications enabled, open
   `%windir%\SysWOW64\odbcad32.exe`. Under Drivers check for the exact
   **Microsoft Access Driver (*.mdb)** (32-bit Jet). If missing, use a
   compatible PC. Leave the old PC unchanged. Do not install drivers or
   substitute ACE. Old Windows and 32-bit operating systems are unqualified.
2. Stop all writers and scheduled tasks. Back up the closed database and
   retain the original. Confirm a standalone MDB without a password and a
   local `katalogos` table. Linked tables and queries are unsupported.
3. Copy the complete `migration` folder to a fresh private writable local
   location. Place a disposable copy named `katalogos.mdb` beside
   `AccessMigration.exe` and double-click the executable. Read the Greek
   result before pressing Enter. Redirected input skips the prompt.
   Exit 0 means success. Exit 2 means stop. If Jet cannot open the MDB,
   retry in a fresh private folder with a short ASCII path.
4. The converter works on another copy. It publishes `katalogos.sqlite`
   beside the executable only after verifying the schema, count, complete
   ID set and every typed value against Jet. Both reads can share a decoding
   error. Use the result only as staging input.
5. After **each** conversion, including cutover, initialize a separate
   private loopback-only installation (`127.0.0.1`). Use the commands above
   from the new program folder with your own absolute paths. Confirm with
   `y` or `yes`, set a password, stop the server, import and restart.
   Never overwrite the managed database.
6. Keep writes frozen and other users out. Compare the count and sample
   records with the old application. Sign in as administrator and open
   `/edit/<id>` for known IDs, or search by name or phone and choose **Ενημέρωση**.
   Check Greek letters, accents, leading zeros and multiline remarks
   **without saving**. Stop on any difference. Verify a backup before use.

On failure or interruption preserve the files. Inspect any published output
and private staging remnants before retrying in a fresh folder. If edits
resumed after rehearsal, freeze writes and repeat the entire procedure with
a fresh closed copy. Allow edits in only one system. Before new writes,
roll back by stopping the rewrite and reopening the untouched old deployment.
After new writes, preserve both databases and reconcile and verify every
accepted change before reopening the old catalog.

## Python fallback · Εναλλακτική με Python

Only this fallback requires Python matching the **32-bit** Jet driver.
Put the original `access_to_sqlite.py` from the package root and a closed
`katalogos.mdb` copy in a fresh private folder. Check for unique non-NULL
integer IDs first. Run the PowerShell example below from that folder.
On failure discard the output and retry in a new folder. Even on reported
success compare the count, all IDs and every field by ID with Access
before following steps 5–6.

Μόνο η εναλλακτική διαδικασία απαιτεί Python ίδιας αρχιτεκτονικής με τον
οδηγό Jet **32 bit**. Βάλτε το αρχικό `access_to_sqlite.py` από τον κεντρικό
φάκελο και αντίγραφο του κλειστού `katalogos.mdb` σε νέο ιδιωτικό φάκελο.
Ελέγξτε πρώτα ότι τα ID είναι μοναδικοί ακέραιοι χωρίς NULL. Εκτελέστε εκεί
το παρακάτω παράδειγμα PowerShell. Σε αποτυχία απορρίψτε το αποτέλεσμα και
δοκιμάστε σε νέο φάκελο. Ακόμη και αν το σενάριο δηλώσει επιτυχία,
συγκρίνετε με την Access το πλήθος, όλα τα ID και κάθε πεδίο ανά ID
πριν ακολουθήσετε τα βήματα 5–6.

```powershell
py -3.12-32 -m venv .venv
.\.venv\Scripts\python.exe -m pip install pyodbc
if (-not (Test-Path .\katalogos.mdb -PathType Leaf)) { throw "Missing MDB" }
if (Test-Path .\katalogos.sqlite*) { throw "Use a fresh folder" }
.\.venv\Scripts\python.exe access_to_sqlite.py
```

Third-party notices / Άδειες τρίτων · `NOTICES.txt`
