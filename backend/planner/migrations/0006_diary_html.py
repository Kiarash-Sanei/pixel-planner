from html import escape

from django.db import migrations


def to_html(apps, schema_editor):
    """Diary entries were plain text; the rich text editor stores HTML."""
    for entry in apps.get_model("planner", "DiaryEntry").objects.all():
        lines = entry.text.replace("\r\n", "\n").rstrip("\n").split("\n")
        entry.text = "".join(f"<p>{escape(line, quote=False)}</p>" for line in lines)
        entry.save(update_fields=["text"])


class Migration(migrations.Migration):
    dependencies = [("planner", "0005_profile")]
    operations = [migrations.RunPython(to_html, migrations.RunPython.noop)]
