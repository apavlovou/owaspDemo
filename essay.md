LINK: https://github.com/apavlovou/owaspDemo

The app is a small notes application made with Django and sqlite. Users can register, log in and write private notes. The flaws are from the 2021 OWASP Top 10 list. Installation is in the README: pip install -r requirements.txt, python manage.py migrate, python manage.py runserver, and then register a couple of users at http://127.0.0.1:8000/. The flawed code is the code that runs and the fix is commented out next to it.

FLAW 1:Broken Access Control
exact source link pinpointing flaw 1: https://github.com/apavlovou/owaspDemo/blob/main/notes/views.py#L85
description of flaw 1: 
Notes belong to one user. The list page filters them with Note.objects.filter(owner=request.user), so it is easy to think the rest of the app does the same. It does not. The edit view loads the note with Note.objects.get(pk=note_id) and never looks at the owner, so the id in the URL is the only thing that decides which note opens. A logged in user can change the id by hand, read a note of another user and save it. The delete view has the same line on line 99, and it is worse, because one request removes the data.
I logged in as bob, opened the note of alice by changing the id in the address, changed the title and saved. The note of alice changed (screenshots/flaw-1-before-1.png and screenshots/flaw-1-before-2.png).

how to fix it:
The fix is one query, note = get_object_or_404(Note, pk=note_id, owner=request.user), line 87. The owner is part of the lookup now, so the id of a foreign note returns 404 instead of the note (screenshots/flaw-1-after-1.png). The check is in the query and not in an if, because an if can be forgotten when the view grows. The delete view gets the same change on line 101.

FLAW 2:Cryptographic Failures
exact source link pinpointing flaw 2: https://github.com/apavlovou/owaspDemo/blob/main/notes/views.py#L29
description of flaw 2:
The register view saves the password with User.objects.create(username=..., password=password). This writes the string to the database as it was typed. Django's own create_user would call set_password and store a hash, but the app does not use it. The login view has the same problem from the other side: it compares user.password == password on line 51, so the stored value has to be the plain password for the login to work. Anybody with the db.sqlite3 file, a backup or read access to the database gets every password, and people reuse passwords.
screenshots/flaw-2-before-1.png shows the users and their passwords printed from the shell.

how to fix it:
The fix is two small changes, create_user on line 31 and check_password on line 53. check_password reads the algorithm from the stored hash, so it works with the PBKDF2 hashes Django makes by default (screenshots/flaw-2-after-1.png). There is one catch. Users created before the fix have plain text in the password column and check_password cannot verify them. I deleted db.sqlite3, migrated and registered the users again. A real system would hash the old rows in a data migration instead, because dropping the user table is not an option.

FLAW 3:Injection
exact source link pinpointing flaw 3: https://github.com/apavlovou/owaspDemo/blob/main/notes/views.py#L110
description of flaw 3:
The search view builds the SQL string with the % operator and puts the search word q straight into it. The owner filter is in the same string, so the input can close the LIKE and add a condition of its own. With the word ' OR '1'='1' -- the database gets this: SELECT * FROM notes_note WHERE owner_id = 2 AND title LIKE '%' OR '1'='1' --%'
The WHERE clause is true for every row and the page lists the notes of all users. I tried it as bob and got the note of alice (screenshots/flaw-3-before-1.png).

how to fix it:
The fix replaces the raw SQL with the ORM, Note.objects.filter(owner=request.user, title__icontains=q) on line 114. The ORM sends the search word as a parameter, so the quotes stay inside the string and cannot change the query. The same payload finds nothing (screenshots/flaw-3-after-1.png). raw() would also be safe with parameters, but the filter is shorter.

FLAW 4:Identification and Authentication Failures
exact source link pinpointing flaw 4: https://github.com/apavlovou/owaspDemo/blob/main/notes/views.py#L43
description of flaw 4:
Nothing limits the number of login attempts. The view checks the password, fails, shows an error and that is all. A script can send as many attempts as it wants, from one address, with no delay. I wrote exploits/bruteforce.py for this. It fetches the login page, reads the CSRF token and posts a list of common passwords in one session. All 20 attempts are answered normally (screenshots/flaw-4-before-1.png).

how to fix it:
The fix keeps a counter in Django's cache under the username. Before the password is checked, the view reads the counter and answers with "Too many failed attempts" when it is 5 or more (lines 44 to 47). A failed attempt increases the counter with a 300 second timeout and a successful login deletes it (line 55). The sixth attempt is stopped (screenshots/flaw-4-after-1.png). The counter lives in the cache, so it does not add rows to the database, and a restart clears it. It is not a complete defence, the cache is per process and usernames can be rotated.

FLAW 5:Security Logging and Monitoring Failures
exact source link pinpointing flaw 4: https://github.com/apavlovou/owaspDemo/blob/main/mysite/settings.py#L133
description of flaw 4:
The app logs nothing that matters. Django writes its own console output, but a failed login is not in it, so the attack from flaw 4 looks the same as normal traffic. There is no file to grep, nothing to alert on and nothing to look at after an incident. screenshots/flaw-5-before-1.png shows the terminal after the bruteforce script: security.log does not exist.

how to fix it:
The fix is a security logger with a FileHandler that writes to security.log (settings.py, line 134) and one logger.warning call in the login view (line 59). I used the level INFO and set propagate to False, so the lines end up in the file and not twice in the console. The message has the username and the remote address. After the fix the same script leaves 20 warning lines (screenshots/flaw-5-after-1.png), which can be read by hand or shipped to a log service. Logging is only half of the category. The other half is somebody reading the log, and that is not something this demo can show.

All five flaws are in the backend, they are from five different categories of the 2021 list, and each of them can be triggered from a browser or with the script in exploits/. The application works the same after every fix, only the result of the attack changes.