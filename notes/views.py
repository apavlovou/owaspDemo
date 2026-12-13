from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.models import User
from django.core.cache import cache
from django.shortcuts import redirect, render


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
            # cache.set(fail_key, cache.get(fail_key, 0) + 1, 300)  # FIX 4
            error = "Invalid username or password."
    return render(request, "notes/login.html", {"error": error})


def logout_view(request):
    auth_logout(request)
    return redirect("index")
