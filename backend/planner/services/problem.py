from django.contrib.auth import get_user_model


class Problem(Exception):
    """Something the caller can fix. The text is shown to them."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def check(form):
    """The form's unsaved row, or its first error as a Problem."""
    if not form.is_valid():
        raise Problem(next(iter(form.errors.values()))[0])
    return form.save(commit=False)


def lock(user):
    """Make other changes to this user's days wait for this transaction. The day itself may not exist yet."""
    get_user_model().objects.select_for_update().get(pk=user.pk)
