import logging

from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.cache import cache
from django.shortcuts import get_object_or_404, redirect, render

from .models import Note

logger = logging.getLogger("security")


def index(request):
    return render(request, "notes/index.html")


def register(request):
    error = None
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")
        if not username or not password:
            error = "Username and password are required."
        elif User.objects.filter(username=username).exists():
            error = "Username is already taken."
        else:
            # FLAW 2: the password is saved to the database as plain text
            user = User.objects.create(username=username, password=password)
            # FIX 2: create_user() hashes the password before saving it
            # user = User.objects.create_user(username=username, password=password)
            auth_login(request, user)
            return redirect("index")
    return render(request, "notes/register.html", {"error": error})


def login_view(request):
    error = None
    if request.method == "POST":
        username = request.POST.get("username", "")
        password = request.POST.get("password", "")

        # FIX 4: stop brute forcing by locking an account for 5 minutes
        # fail_key = "login_fail_" + username
        # if cache.get(fail_key, 0) >= 5:
        #     return render(request, "notes/login.html",
        #                   {"error": "Too many failed attempts. Try again in 5 minutes."})

        user = User.objects.filter(username=username).first()
        # FLAW 2: the password is compared as plain text
        if user is not None and user.password == password:
        # FIX 2: compare the given password against the stored hash
        # if user is not None and user.check_password(password):
            auth_login(request, user)
            # cache.delete(fail_key)  # FIX 4
            return redirect("index")
        else:
            # FIX 5: write failed logins to security.log so they can be noticed
            # logger.warning("Failed login for user %s from %s", username, request.META.get("REMOTE_ADDR"))
            # cache.set(fail_key, cache.get(fail_key, 0) + 1, 300)  # FIX 4
            error = "Invalid username or password."
    return render(request, "notes/login.html", {"error": error})


def logout_view(request):
    auth_logout(request)
    return redirect("index")


@login_required
def note_list(request):
    if request.method == "POST":
        title = request.POST.get("title", "")
        body = request.POST.get("body", "")
        if title and body:
            Note.objects.create(owner=request.user, title=title, body=body)
        return redirect("note_list")
    notes = Note.objects.filter(owner=request.user).order_by("-created")
    return render(request, "notes/note_list.html", {"notes": notes})


@login_required
def note_edit(request, note_id):
    # FLAW 1: the owner is not checked, any logged in user can edit any note
    note = Note.objects.get(pk=note_id)
    # FIX 1: only find the note if it belongs to the current user
    # note = get_object_or_404(Note, pk=note_id, owner=request.user)
    if request.method == "POST":
        note.title = request.POST.get("title", "")
        note.body = request.POST.get("body", "")
        note.save()
        return redirect("note_list")
    return render(request, "notes/note_form.html", {"note": note})


@login_required
def note_delete(request, note_id):
    # FLAW 1: the owner is not checked, any logged in user can delete any note
    note = Note.objects.get(pk=note_id)
    # FIX 1: only find the note if it belongs to the current user
    # note = get_object_or_404(Note, pk=note_id, owner=request.user)
    note.delete()
    return redirect("note_list")


@login_required
def note_search(request):
    q = request.GET.get("q", "")
    # FLAW 3: the search word is put straight into the SQL query
    sql = ("SELECT * FROM notes_note WHERE owner_id = %d AND title LIKE '%%%s%%'"
           % (request.user.id, q))
    notes = Note.objects.raw(sql)
    # FIX 3: let the ORM build a parameterized query
    # notes = Note.objects.filter(owner=request.user, title__icontains=q)
    return render(request, "notes/note_list.html", {"notes": notes, "q": q})
