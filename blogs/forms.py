import os

from django import forms
from django.core.exceptions import ValidationError

from blog.validators import ATTACHMENT_EXTENSIONS, MAX_ATTACHMENT_SIZE, format_mb

from .models import BlogPost, Comment, File


class BlogPostForm(forms.ModelForm):
    """Форма создания и редактирования публикации.

    Пользователь редактирует только поля title и text.
    Поля owner и date_added не включаются в форму:
    автор назначается в представлении, дата проставляется автоматически.
    """

    class Meta:
        model = BlogPost
        fields = ('title', 'text')
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'О чём пишем?'}),
            'text': forms.Textarea(attrs={'class': 'form-control', 'rows': 8}),
        }


class CommentForm(forms.ModelForm):
    """Форма добавления комментария к публикации (дополнительная возможность)."""

    class Meta:
        model = Comment
        fields = ('text',)
        widgets = {
            'text': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Ваш комментарий…',
            }),
        }
        labels = {'text': 'Новый комментарий'}


class AttachmentForm(forms.ModelForm):
    """Форма прикрепления файла к публикации (дополнительная возможность).

    Требования задания к загружаемым файлам:
    - владелец — проверяется в представлении (файл прикрепляется
      только к своей публикации: get_object_or_404(..., owner=request.user));
    - тип — белый список расширений и MIME-типов (здесь и в валидаторах поля);
    - размер — не больше MAX_ATTACHMENT_SIZE (валидаторы поля модели).
    """

    class Meta:
        model = File
        fields = ('title', 'file_path')
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Название файла',
            }),
        }
        labels = {
            'title': 'Название файла',
            'file_path': 'Файл',
        }

    def clean_file_path(self):
        """Дополнительная проверка типа файла по расширению и MIME-типу."""
        file = self.cleaned_data.get('file_path')
        if not file:
            return file

        extension = os.path.splitext(file.name)[1].lstrip('.').lower()
        if extension not in ATTACHMENT_EXTENSIONS:
            raise ValidationError(
                'Недопустимый тип файла. Разрешены: '
                + ', '.join(ATTACHMENT_EXTENSIONS) + '.'
            )

        content_type = getattr(file, 'content_type', '') or ''
        allowed_mimes = {
            'image/jpeg', 'image/png', 'image/gif', 'image/webp',
            'application/pdf', 'text/plain',
            'application/msword',
            'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'application/vnd.ms-excel',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'application/vnd.ms-powerpoint',
            'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            'application/zip', 'application/x-zip-compressed',
        }
        # Браузеры иногда присылают .doc/.xls как octet-stream — в этом случае
        # достаточно проверки расширения, выполненной выше
        if content_type not in allowed_mimes and content_type != 'application/octet-stream':
            raise ValidationError('Недопустимый тип файла.')

        return file

    def clean(self):
        cleaned_data = super().clean()
        file = cleaned_data.get('file_path')
        if file and file.size > MAX_ATTACHMENT_SIZE:
            self.add_error(
                'file_path',
                f'Файл слишком большой (максимум {format_mb(MAX_ATTACHMENT_SIZE)}).',
            )
        return cleaned_data
