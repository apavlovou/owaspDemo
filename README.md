# owaspDemo

Notes app for the course project. Django and sqlite, nothing else.

The app has five flaws from the OWASP top 10 (2021) list. The flawed code is
the code that runs, the fix is commented out next to it and marked with FIX.

Needs python 3.10+ and django 4.2+. The same commands work on windows, linux
and mac:

    pip install -r requirements.txt
    python manage.py migrate
    python manage.py runserver

Then open http://127.0.0.1:8000/ and register two users.

If you uncomment the fix for flaw 2, the users that were made before that
cannot log in anymore, because their passwords were saved as plain text.
Delete db.sqlite3, run migrate again and register the users again.

exploits/bruteforce.py tries passwords for the user alice. It needs the server
to be running.
