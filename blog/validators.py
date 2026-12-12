"""Проверки загружаемых файлов: тип и допустимый размер.

Требование задания: для загружаемых файлов нужны проверки владельца,
типа и размера. Владелец проверяется в представлениях через
``get_object_or_404(..., owner=request.user)`` — файл можно прикрепить
только к своей публикации. Тип и размер проверяются валидаторами ниже
на уровне полей модели и форм (действуют и в админке, и на сайте).
"""

from django.core.exceptions import ValidationError
from django.core.validators import FileExtensionValidator

# Допустимые размеры загружаемых файлов
MAX_ATTACHMENT_SIZE = 5 * 1024 * 1024   # 5 МБ — вложения к публикациям
MAX_AVATAR_SIZE = 2 * 1024 * 1024       # 2 МБ — аватар профиля

# Белые списки расширений (в нижнем регистре, без точек)
IMAGE_EXTENSIONS = ['jpg', 'jpeg', 'png', 'gif', 'webp']
DOCUMENT_EXTENSIONS = ['pdf', 'txt', 'doc', 'docx', 'xls', 'xlsx', 'ppt', 'pptx', 'zip']
ATTACHMENT_EXTENSIONS = IMAGE_EXTENSIONS + DOCUMENT_EXTENSIONS

# Валидатор типа файла по расширению (применяется к полю File.file_path)
validate_attachment_extension = FileExtensionValidator(
    ATTACHMENT_EXTENSIONS,
    message='Недопустимый тип файла. Разрешены: %(allowed_extensions)s.',
)


def format_mb(size_in_bytes):
    """Человекочитаемый размер: 5242880 -> '5 МБ'."""
    return f'{size_in_bytes / (1024 * 1024):.0f} МБ'


def _validate_size(file, max_size, what):
    if file is None:
        return
    # file.size может упасть на закрытом/пустом файле — такого не должно
    # случаться в формах, но проверку делаем аккуратно
    try:
        size = file.size
    except (AttributeError, OSError):
        return
    if size > max_size:
        raise ValidationError(
            f'Файл слишком большой (максимум {format_mb(max_size)}): '
            f'{what} не может превышать {format_mb(max_size)}.'
        )


def validate_attachment_size(file):
    """Размер вложения к публикации — не больше MAX_ATTACHMENT_SIZE."""
    _validate_size(file, MAX_ATTACHMENT_SIZE, 'вложение')


def validate_avatar_size(file):
    """Размер аватара — не больше MAX_AVATAR_SIZE."""
    _validate_size(file, MAX_AVATAR_SIZE, 'аватар')
