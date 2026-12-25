
from django.db import migrations


def link_legacy_invoices(apps, schema_editor):
    Invoice = apps.get_model("finance", "Invoice")
    Enrollment = apps.get_model("catalog", "Enrollment")

    db_alias = schema_editor.connection.alias

    invoices = Invoice.objects.using(db_alias).filter(
        course_class__isnull=True
    )

    for invoice in invoices.iterator():
        class_ids = list(
            Enrollment.objects.using(db_alias)
            .filter(
                student__student_code=invoice.student_code,
                course_class__name=invoice.class_name,
            )
            .values_list("course_class_id", flat=True)
            .distinct()[:2]
        )

        if len(class_ids) == 1:
            Invoice.objects.using(db_alias).filter(
                pk=invoice.pk
            ).update(course_class_id=class_ids[0])


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0003_alter_invoice_unique_together_invoice_course_class_and_more'),
    ]

    operations = [
        migrations.RunPython(
            link_legacy_invoices,
            migrations.RunPython.noop,
        ),
    ]
