from django.db import migrations, models

def add_is_active_to_auth_group_and_drop_groups(apps, schema_editor):
    connection = schema_editor.connection
    with connection.cursor() as cursor:
        tables = connection.introspection.table_names(cursor)

        # 1. Add is_active column to auth_group if it doesn't exist yet
        auth_group_cols = [c.name for c in connection.introspection.get_table_description(cursor, 'auth_group')]
        if 'is_active' not in auth_group_cols:
            cursor.execute("ALTER TABLE auth_group ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT TRUE;")

        # 2. If 'groups' table exists, migrate data and drop 'groups' table
        if 'groups' in tables:
            groups_cols = [c.name for c in connection.introspection.get_table_description(cursor, 'groups')]
            if 'is_active' in groups_cols and 'group_ptr_id' in groups_cols:
                cursor.execute("""
                    UPDATE auth_group 
                    SET is_active = groups.is_active 
                    FROM groups 
                    WHERE auth_group.id = groups.group_ptr_id;
                """)
            cursor.execute("DROP TABLE IF EXISTS groups CASCADE;")

def reverse_add_is_active(apps, schema_editor):
    connection = schema_editor.connection
    with connection.cursor() as cursor:
        auth_group_cols = [c.name for c in connection.introspection.get_table_description(cursor, 'auth_group')]
        if 'is_active' in auth_group_cols:
            cursor.execute("ALTER TABLE auth_group DROP COLUMN is_active;")

class Migration(migrations.Migration):

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
        ('core', '0002_user_face_encodings_user_face_images'),
    ]

    operations = [
        migrations.RunPython(
            add_is_active_to_auth_group_and_drop_groups,
            reverse_add_is_active
        ),
    ]
