# Разовый перенос существующих публикаций на пользователя (как в Learning Log:
# безопасный перенос данных при добавлении владельца). Поле owner добавлено
# в 0002 с null=True, здесь старым записям без автора назначается существующий
# пользователь, а в 0004 поле делается обязательным (null=False).
# Постоянное значение default=1 в модели не задаётся — разовое значение
# используется только во время миграции.

from django.db import migrations


def assign_owner_to_existing_posts(apps, schema_editor):
    """Назначает публикации без автора существующему пользователю.

    Приоритет: первый суперпользователь, иначе первый зарегистрированный
    пользователь. Публикации обычно создаются через админку суперпользователем,
    поэтому перенос на него повторяет реальную историю данных.
    """
    BlogPost = apps.get_model('blogs', 'BlogPost')
    User = apps.get_model('users', 'User')

    orphan_posts = BlogPost.objects.filter(owner__isnull=True)
    if not orphan_posts.exists():
        return  # Все публикации уже имеют автора — переносить нечего

    user = (
        User.objects.filter(is_superuser=True).order_by('id').first()
        or User.objects.order_by('id').first()
    )
    if user is None:
        raise RuntimeError(
            'Не найден ни один пользователь для переноса существующих публикаций. '
            'Сначала создайте суперпользователя: python manage.py createsuperuser, '
            'затем повторите миграцию.'
        )

    count = orphan_posts.update(owner=user)
    print(f'Перенесено существующих публикаций на пользователя "{user.username}": {count}')


def unassign_owner(apps, schema_editor):
    """Обратный перенос: возвращает публикациям пустого автора."""
    BlogPost = apps.get_model('blogs', 'BlogPost')
    User = apps.get_model('users', 'User')
    user = (
        User.objects.filter(is_superuser=True).order_by('id').first()
        or User.objects.order_by('id').first()
    )
    if user is not None:
        BlogPost.objects.filter(owner=user).update(owner=None)


class Migration(migrations.Migration):

    dependencies = [
        ('blogs', '0002_blogpost_owner'),
        ('users', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(assign_owner_to_existing_posts, unassign_owner),
    ]
