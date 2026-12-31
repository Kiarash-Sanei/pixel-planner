import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the app's one user from APP_USERNAME and APP_PASSWORD. There is no sign-up."

    def add_arguments(self, parser):
        parser.add_argument("--reset-password", action="store_true", help="Set an existing user's password to APP_PASSWORD.")

    def handle(self, *, reset_password, **options):
        username, password = os.environ.get("APP_USERNAME"), os.environ.get("APP_PASSWORD")
        if not username or not password:
            raise CommandError("Set APP_USERNAME and APP_PASSWORD.")
        user, created = get_user_model().objects.get_or_create(username=username)
        # This runs on every deploy, so it must not undo a password changed in the app.
        if created or reset_password:
            user.set_password(password)  # Also logs out every existing session.
            user.save()
        self.stdout.write(f"User {username} is ready.")
