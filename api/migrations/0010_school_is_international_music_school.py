from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("api", "0009_academicresult_assessment_type_and_more"),
    ]

    operations = [
        migrations.AddField(
            model_name="school",
            name="is_international_music_school",
            field=models.BooleanField(
                default=False,
                verbose_name="International music school",
            ),
        ),
    ]
