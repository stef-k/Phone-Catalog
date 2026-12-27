# Phone Catalog 2.0 · Μεταφορά και επαναφορά

[English](docs/guide.md) · [Ελληνικά](docs/guide.el.md) · [Access](migration/README.md)

## Ελληνικά

**Για κενό κατάλογο** ακολουθήστε την [πρώτη εγκατάσταση](docs/guide.el.md#από-πού-ξεκινώ).
Για υπάρχοντα δεδομένα κάντε πρώτα πρόβα με αντίγραφα σε ιδιωτικό υπολογιστή.
Κρατήστε ανέπαφα την παλιά εφαρμογή και τα δεδομένα. Αποσυμπιέστε τη νέα
έκδοση σε διαφορετικό φάκελο. Εκτελέστε τις εντολές από τη γραμμή εντολών
μέσα στον νέο φάκελο `Katalogos` με δικές σας απόλυτες τοπικές διαδρομές.
Χρησιμοποιείτε το ίδιο `--data-dir` σε κάθε εντολή για τη συγκεκριμένη εγκατάσταση.

Αν έχετε ήδη έκδοση 2.0, προχωρήστε στην ενότητα [Αντίγραφο ασφαλείας
και επαναφορά 2.0](#αντίγραφο-ασφαλείας-και-επαναφορά-20). Η εντολή `--import-sqlite` αφορά μόνο παλαιότερα δεδομένα.

### Από Access ή SQLite 1.0.1

**Πριν από την πρόβα και ξανά πριν από το τελικό αντίγραφο**, ολοκληρώστε
τις αλλαγές και σταματήστε τις εγγραφές. Αν ο παλιός διακομιστής εκκινεί
με εργασία CMD, ελέγξτε μια γνωστή εγγραφή και σημειώστε τη θύρα και το PID
στην Εποπτεία πόρων. Απενεργοποιήστε και τερματίστε την εργασία. Τα Windows
μπορεί να σταματήσουν μόνο το CMD. Περιμένετε έως 45 δευτερόλεπτα. Αν η θύρα
δέχεται ακόμη συνδέσεις, ακολουθήστε το [βήμα 4 του Χρονοπρογραμματιστή](docs/guide.el.md#διακοπή-της-προγραμματισμένης-εργασίας)
για αναγκαστική διακοπή μόνο αφού ελέγξετε ξανά εγγραφή, θύρα, PID,
λογαριασμό, διαδρομή εκτελέσιμου και ότι δεν γίνονται εγγραφές. Αν έχετε
αμφιβολίες, αφήστε την εργασία απενεργοποιημένη και καλέστε τον διαχειριστή.
Μέχρι τη μετάβαση αφήστε την εργασία απενεργοποιημένη με την ίδια ενέργεια.

Σταματήστε όλες τις εφαρμογές, τις εργασίες και τις εγγραφές. Πριν από την
αντιγραφή επιβεβαιώστε ότι η παλιά διεργασία έχει σταματήσει και η θύρα δεν
δέχεται συνδέσεις. Αντιγράψτε ολόκληρη την παλιά εγκατάσταση και την πραγματική
βάση, ακόμη και αν είναι αλλού.

- **Access**. Ακολουθήστε τις [οδηγίες του μετατροπέα](migration/README.md)
  για τον έλεγχο του οδηγού Jet 32 bit, το κλειστό αντίγραφο MDB και την
  εναλλακτική με το αρχικό σενάριο Python. Χρησιμοποιήστε το επαληθευμένο
  `katalogos.sqlite` αποκλειστικά ως πηγή εισαγωγής. Τα παρακάτω βήματα 1–4
  εξηγούν τα βήματα 5–6 του μετατροπέα. Κάντε μία μόνο εισαγωγή.
- **SQLite 1.0.1**. Ελέγξτε πρώτα τη μεταβλητή `KATALOGOS_DB_PATH`, έπειτα
  το `DATABASE_PATH` στο `diadromi_basis_dedomenon.txt` και τέλος το
  `katalogos.sqlite` δίπλα στο παλιό εκτελέσιμο. Αντιγράψτε την κλειστή
  βάση μαζί με όλα τα αντίστοιχα `-wal`, `-shm` και `-journal` που υπάρχουν
  σε χωριστό εγγράψιμο φάκελο, χωρίς μετονομασία. Συγκρίνετε το σύνολο
  με το πρωτότυπο. Η απουσία αρχείου WAL μπορεί να περάσει απαρατήρητη
  και να λείπουν εγγραφές. Ποτέ μην αντιγράφετε μόνο την ενεργή βάση.

1. Εκκινήστε με `Katalogos.exe --data-dir "C:\Private\New"` σε νέο κενό
   φάκελο με πρόσβαση μόνο από `127.0.0.1`. Ελέγξτε τον προορισμό,
   δώστε `y` ή `yes`, ορίστε νέο κωδικό και μετά την εκκίνηση σταματήστε
   με Ctrl+C. Μη μεταφέρετε παλιές ρυθμίσεις, `password.txt` ή μυστικά.
2. Με σταματημένο διακομιστή εκτελέστε την παρακάτω εντολή, προσαρμόζοντας
   τη διαδρομή της πηγής. Απαιτούνται και οι δύο επιλογές, καθεμία μία φορά.
   Ο προορισμός πρέπει να έχει ήδη αρχικοποιηθεί και να μην έχει εγγραφές.
   Αποφύγετε συνδέσμους και κοινόχρηστους δίσκους.

   ```bat
   Katalogos.exe --import-sqlite "C:\Private\Stage\katalogos.sqlite" --data-dir "C:\Private\New"
   echo %ERRORLEVEL%
   ```

3. Με έξοδο 0 ελέγξτε πλήθος και προορισμό. Με έξοδο 2 ή διακοπή σταματήστε.
   Ελέγξτε μήπως η εισαγωγή ολοκληρώθηκε πριν χαθεί η απάντηση. Διατηρήστε
   και τα δύο αντίγραφα. Ελέγξτε διαδρομές, δικαιώματα, κλειδώματα και
   πληρότητα αρχείων. Για νέα προσπάθεια ξεκινήστε από επαληθευμένη πηγή σε
   νέους φακέλους. Μην αδειάζετε ή αντικαθιστάτε τη βάση.
4. Εκκινήστε ξανά όπως στο βήμα 1. Κρατήστε κλειστή την πρόσβαση τρίτων.
   Συγκρίνετε το πλήθος και αντιπροσωπευτικές εγγραφές με την παλιά εφαρμογή
   χωρίς αλλαγές. Συνδεθείτε, αναζητήστε όνομα ή αριθμό και ανοίξτε
   **Ενημέρωση** ή `/edit/<id>` **χωρίς αποθήκευση**. Ελέγξτε ελληνικά,
   τόνους, αρχικά μηδενικά και πολυγραμμικές παρατηρήσεις. Σε διαφορά
   σταματήστε. Πάρτε επαληθευμένο αντίγραφο ασφαλείας πριν δώσετε πρόσβαση.

Για το παλιό δίκτυο, τα `KATALOGOS_HOST` και `KATALOGOS_PORT` υπερίσχυαν
αντίστοιχα των `HOST` και `PORT` του `server.txt`. Η 2.0 αγνοεί τις παλιές
ρυθμίσεις, μαζί με `KATALOGOS_ADMIN_PASSWORD` και `KATALOGOS_SECRET_KEY`.
Μεταφέρετε μόνο τις επιθυμητές τιμές `host` και `port` στο `[server]` του
`settings.toml` μετά τους ιδιωτικούς ελέγχους. Μην ενεργοποιήσετε αυτόματα
πρόσβαση από το δίκτυο.

### Αντίγραφο ασφαλείας και επαναφορά 2.0

- Για επαληθευμένο στιγμιότυπο, ακόμη και κατά τη λειτουργία, εκτελέστε
  `Katalogos.exe --backup --data-dir "C:\Private\New" --non-interactive`.
  Ελέγξτε αμέσως `echo %ERRORLEVEL%` για 0 και νέο αρχείο `.sqlite`
  στον φάκελο `backups` των δεδομένων. Για καθημερινή λήψη χρησιμοποιήστε
  ξεχωριστή εργασία με τον ίδιο λογαριασμό, χωρίς παράλληλες εκτελέσεις.
  Δεν γίνεται αυτόματη διαγραφή. Ελέγχετε τον χώρο. Αν λείπει ή απέτυχε
  η λήψη, κρατήστε το τελευταίο έγκυρο σύνολο, ελέγξτε διαδρομή, χώρο και
  δικαιώματα και ξαναδοκιμάστε.
- Φυλάξτε ιδιωτικά σε άλλο μέσο εκτός υπολογιστή το στιγμιότυπο,
  το αντίστοιχο πακέτο και χωριστά τα αρχεία `settings.toml`, `auth.json`,
  `.initialized`, `.auth-initialized` και `.database-initialized` της ίδιας
  εγκατάστασης. Μην αλλάζετε ρυθμίσεις ή κωδικό κατά τη λήψη τους.
- Για επαναφορά αντιγράψτε τα πέντε αρχεία σε νέο κενό ιδιωτικό φάκελο.
  Προσθέστε το στιγμιότυπο με όνομα `database.filename` (συνήθως
  `katalogos.sqlite`), χωρίς παλιά συνοδευτικά αρχεία της βάσης.
  **Μη χρησιμοποιήσετε `--import-sqlite`**. Στο αντίγραφο ορίστε
  `host = "127.0.0.1"` και ελεύθερη θύρα στο `[server]`. Δοκιμάστε με
  HTTPS ή θέστε προσωρινά `secure_cookie = false` στο `[authentication]`
  μόνο στο απομονωμένο τοπικό αντίγραφο.
- Εκκινήστε με `Katalogos.exe --data-dir "C:\Private\Restore"` για τον νέο
  φάκελο. Αν ζητηθεί δημιουργία βάσης, ακυρώστε. Ελέγξτε εκκίνηση,
  ακεραιότητα, σύνδεση, κατάλογο και όλα τα ID και πεδία έναντι του σημείου
  επαναφοράς. Συγκρίνετε τις βάσεις για ακριβή έλεγχο NULL και αλλαγών
  γραμμής. Ελέγξτε εξαγωγή Excel. Αναμενόμενο 422 χωρίς αρχείο για γνωστή
  ασύμβατη τιμή χρειάζεται τεκμηρίωση, ακριβή σύγκριση και χωριστή επιτυχή
  δοκιμή με συμβατά δεδομένα. Κάθε άλλη απόκλιση σταματά τη μετάβαση.
  Με σταματημένο διακομιστή αλλάξτε τον επαναφερμένο κωδικό με
  `Katalogos.exe --set-password --data-dir "C:\Private\Restore"` πριν από την κανονική χρήση.

### Τελική μετάβαση και επιστροφή

Σταματήστε όλες τις εργασίες και τις εγγραφές. Επαναλάβετε τους παραπάνω
ελέγχους διακοπής. Επιβεβαιώστε ότι η παλιά
διεργασία έχει σταματήσει και η θύρα δεν δέχεται συνδέσεις. Διατηρήστε
το πλήρες παλιό σύστημα. Επαναλάβετε τη διαδικασία από **νέο τελικό αντίγραφο** σε νέο κενό
φάκελο, μαζί με τη μετατροπή Access όπου χρειάζεται. Μη χρησιμοποιήσετε
το αντίγραφο της πρόβας. Ελέγξτε ξανά έναντι της παλιάς βάσης, μαζί με τις
αλλαγές μετά την πρόβα. Ενημερώστε ταυτόχρονα τις διαδρομές προγράμματος
και δεδομένων για εκκίνηση από επιφάνεια εργασίας και από εργασίες.
Μόνο τώρα [αλλάξτε την ενέργεια](docs/guide.el.md#αυτόματη-εκκίνηση) της απενεργοποιημένης
εργασίας CMD, αν υπάρχει. Η εργασία πρέπει να εκκινεί απευθείας
το νέο `Katalogos.exe` με όρισμα `--scheduled` και τυχόν `--data-dir`.
Επαναφέρετε τις επιθυμητές ρυθμίσεις και ελέγξτε τη σύνδεση, με HTTPS όπου
χρησιμοποιείται. Επιτρέψτε αλλαγές σε ένα μόνο σύστημα.

Πριν από νέες αλλαγές, για επιστροφή σταματήστε τη νέα έκδοση και επαναφέρετε
τις διαδρομές προς το ανέπαφο παλιό πρόγραμμα και τα δεδομένα του.
Μετά από αλλαγές, κρατήστε και τα δύο σύνολα και αντιπαραβάλετε, μεταφέρετε
και επαληθεύστε όλες τις αποδεκτές αλλαγές πριν ανοίξετε ξανά το παλιό
σύστημα. Μην ανοίξετε τη νέα βάση με παλιό εκτελέσιμο.

### Προαιρετική μεταφορά CSV προς Access

Με Python 3, σε νέο ιδιωτικό φάκελο βάλτε το `sqlite_to_access.py` και ένα
επαληθευμένο αυτοτελές αντίγραφο στιγμιοτύπου με όνομα `katalogos.sqlite`.
Βεβαιωθείτε ότι υπάρχει η βάση και λείπει το `katalogos.csv`. Το σενάριο
μπορεί να δημιουργήσει κενή βάση ή να αντικαταστήσει υπάρχον CSV. Εκτελέστε
εκεί `py -3 sqlite_to_access.py`. Σε αποτυχία απορρίψτε το αποτέλεσμα,
ελέγξτε το αντίγραφο και τα δικαιώματα και δοκιμάστε σε νέο φάκελο.
Εισαγάγετε το CSV σε νέο πίνακα Access ως UTF-8 με κόμμα και επικεφαλίδες,
ακέραιο ID κατάλληλου εύρους και πέντε πεδία κειμένου. Ελέγξτε κάθε τιμή
ανά ID. Η σειρά δεν είναι εγγυημένη και η Access ίσως δεν χωρά όλα τα ID.
Τα NULL και τα κενά κείμενα γίνονται κενά πεδία. Διατηρούνται και κείμενα
που μοιάζουν με τύπους. Μην ανοίξετε το CSV σε λογιστικό φύλλο και μην
το χρησιμοποιήσετε για επαναφορά.

## English

**Starting empty?** Follow [new installation](docs/guide.md#start-here). For existing records,
rehearse privately with copies first. Keep the old program and data intact.
Extract the new package into a separate folder. Run these commands in Command
Prompt in the new `Katalogos` folder. Substitute your own absolute local paths
and use the same `--data-dir` for every command on a given installation.

If you already use 2.0, go to [Back up and restore a 2.0 installation](#back-up-and-restore-a-20-installation).
The `--import-sqlite` command is for legacy data only.

### From Access or SQLite 1.0.1

**Before both the rehearsal copy and the final backup**, finish edits
and freeze writes. If a CMD task runs the old server, check a known entry
and record the listening port and PID in Resource Monitor. Disable and end
the task. Windows may stop only CMD. Wait up to 45 seconds. If the listener
remains, follow [Scheduler step 4](docs/guide.md#stop-the-scheduled-task) for a forced stop only after
rechecking the entry, port, PID, account, executable path and absence of
writes. If unsure, leave the task disabled and contact the administrator.
Keep the task disabled and its action unchanged until cutover.

Stop all applications, tasks and writers. Verify that both the old server
process and its listener are gone before copying. Back up the old deployment
and the actual database, including any external path.

- **Access**. Follow the [converter guide](migration/README.md) for the
  32-bit Jet driver check, closed MDB copy and original Python fallback.
  Use the verified `katalogos.sqlite` only as import input. Steps 1–4 below
  expand steps 5–6 of the converter guide. Import only once.
- **SQLite 1.0.1**. Locate the file using `KATALOGOS_DB_PATH` first, then
  `DATABASE_PATH` in `diadromi_basis_dedomenon.txt`, then `katalogos.sqlite`
  beside the old executable. Copy the stopped file with every matching
  `-wal`, `-shm` and `-journal` present into a separate writable staging
  folder. Keep names unchanged and compare the set to the original.
  Missing WAL records can go undetected. Never copy a live main file alone.

1. Run `Katalogos.exe --data-dir "C:\Private\New"` against a new empty
   folder on loopback only (`127.0.0.1`). Check the destination, confirm
   with `y` or `yes`, set a new password and stop with Ctrl+C after startup.
   Leave old settings, `password.txt` and secrets behind.
2. With the server stopped, run the following command using your actual
   staging path. Use exactly these two options once each. The destination
   must be initialized and empty. Avoid links and network drives.

   ```bat
   Katalogos.exe --import-sqlite "C:\Private\Stage\katalogos.sqlite" --data-dir "C:\Private\New"
   echo %ERRORLEVEL%
   ```

3. On exit 0 verify the reported count and destination. On exit 2 or
   interruption stop and inspect. Import may have committed before the
   reply was lost. Keep both copies. Check paths, permissions, locks and
   source completeness. Retry from a verified source in fresh folders.
   Never empty or overwrite a database to retry.
4. Restart as in step 1. Keep other users out and writes frozen. Compare
   count and representative records with the old application. Sign in,
   search by name or phone and choose **Ενημέρωση**, or open `/edit/<id>`
   **without saving**. Check Greek names, accents, leading zeros and
   multiline remarks. Stop on any difference. Make a verified backup before
   allowing access.

For each old network setting, `KATALOGOS_HOST` or `KATALOGOS_PORT` overrode
`HOST` or `PORT` in `server.txt`. Version 2.0 ignores the old inputs, including
`KATALOGOS_ADMIN_PASSWORD` and `KATALOGOS_SECRET_KEY`. Transfer only intended
`host` and `port` values to `[server]` in `settings.toml` after private checks.
Never assume the old all-interfaces setting is appropriate.

### Back up and restore a 2.0 installation

- Run `Katalogos.exe --backup --data-dir "C:\Private\New" --non-interactive`
  for a verified online snapshot. Immediately check `echo %ERRORLEVEL%` for
  0 and a new `.sqlite` file under `backups` in the data folder. For daily
  backups use a separate task under the same account with no overlapping
  runs. Monitor space. There is no automatic pruning. On failure or missed
  output keep the last good set, check paths, space and permissions and retry.
- Protect the snapshot and matching program package off the host. Separately
  preserve `settings.toml`, `auth.json`, `.initialized`, `.auth-initialized`
  and `.database-initialized` from that installation with the set. Keep
  credentials and settings stable while gathering the files.
- Restore those five files to a **new empty private folder**. Add the
  snapshot under `database.filename` (normally `katalogos.sqlite`), leaving
  old journals behind. **Never use `--import-sqlite` here.** On this copy
  set `host = "127.0.0.1"` and an unused port under `[server]`. Verify
  through HTTPS or temporarily set `secure_cookie = false` under
  `[authentication]` only on the isolated loopback copy.
- Start with `Katalogos.exe --data-dir "C:\Private\Restore"` using that
  folder. Decline any creation prompt. Verify startup, integrity, login,
  directory and every ID and field against the recovery point. Compare
  databases for exact NULL and line-ending checks. Verify Excel export.
  A known unsupported source value can yield an expected 422 with no file.
  Document it, confirm exact data and test successful export separately on
  compatible records. Any unexplained failure or difference blocks cutover.
  Stop the server and rotate the restored password locally with
  `Katalogos.exe --set-password --data-dir "C:\Private\Restore"` before live use.

### Final switch and rollback

Stop all tasks and writers. Repeat the shutdown checks above. Confirm the
old server process and listener are gone. Preserve the complete old deployment. Repeat
the procedure from a **fresh final backup** into a new empty folder, including
Access conversion where applicable. Keep the rehearsal copy separate. Recheck
against the stopped source, including changes made since rehearsal. Switch
program and data paths for desktop and scheduled use together. Only now
[change the action of the disabled CMD task](docs/guide.md#run-at-startup), if present.
The task must launch the new `Katalogos.exe` directly with `--scheduled`
and any `--data-dir` override. Restore intended settings and verify login,
including HTTPS where applicable.
Permit edits in one system at a time.

Before new writes, roll back by stopping the new instance and pointing
both launchers back to the untouched old program and its own data. After
new writes preserve both sets, reconcile and verify every accepted change
before reopening the old system. Never use old binaries on migrated data.

### Optional CSV transfer to Access

With Python 3, put `sqlite_to_access.py` and a verified standalone snapshot
copy named `katalogos.sqlite` into a fresh private folder. Check the input
exists and `katalogos.csv` is absent. The script can create a missing database
or overwrite a CSV. Run `py -3 sqlite_to_access.py` there. On failure discard
the output, check the snapshot and permissions and retry in a fresh folder.
Import the CSV into a new Access table using UTF-8, comma separators, headers,
a compatible integer ID and five text columns. Check every field by ID.
Order is unspecified and Access may not represent every ID. NULL and empty
text both become blank. Formula-like text remains literal in the file.
Avoid opening CSV in a spreadsheet. Never use it for rollback.
