import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the app's one user from APP_USERNAME and APP_PASSWORD, or update their password. There is no sign-up."

    def handle(self, **options):
        username, password = os.environ.get("APP_USERNAME"), os.environ.get("APP_PASSWORD")
        if not username or not password:
            raise CommandError("Set APP_USERNAME and APP_PASSWORD.")
        user, created = get_user_model().objects.get_or_create(username=username)
        if created or not user.check_password(password):
            user.set_password(password)  # Also logs out every existing session.
            user.save()
        self.stdout.write(f"User {username} is ready.")
