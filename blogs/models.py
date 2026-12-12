from django.conf import settings
from django.db import models
from django.urls import reverse

from blog.validators import validate_attachment_extension, validate_attachment_size


class Hashtag(models.Model):
    text = models.CharField(max_length=30, verbose_name='Хэштег')
    is_active = models.BooleanField(default=True, verbose_name='Активен')
    created_at = models.DateTimeField(verbose_name='Дата создания', auto_now_add=True)
    slug = models.SlugField(null=False, unique=True)

    class Meta:
        verbose_name = 'Хэштег'
        verbose_name_plural = 'Хэштеги'

    def __str__(self):
        return self.text

    def get_absolute_url(self):
        return reverse('hashtag-posts', kwargs={'slug': self.slug})


class ReportReason(models.Model):
    text = models.CharField(max_length=30, verbose_name='Причина жалобы')
    created_at = models.DateTimeField(verbose_name='Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Жалоба'
        verbose_name_plural = 'Жалобы'

    def __str__(self):
        return self.text


class BlogPost(models.Model):
    """Публикация блога.

    Обязательные поля задания: title, text, date_added, owner.
    """

    title = models.CharField(max_length=200, verbose_name='Заголовок публикации')
    text = models.TextField(verbose_name='Текст публикации')
    date_added = models.DateTimeField(auto_now_add=True, verbose_name='Дата публикации')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='Дата изменения')

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='posts',
        verbose_name='Автор',
    )

    # Дополнительные возможности (сверх задания)
    comments_allowed = models.BooleanField(default=True, verbose_name='Разрешено ли комментировать')
    files = models.ManyToManyField(
        'blogs.File', blank=True, related_name='post_file', verbose_name='Прикреплённые файлы'
    )
    hashtags = models.ManyToManyField(
        'blogs.Hashtag', blank=True, related_name='hashtag_posts', verbose_name='Хэштеги'
    )
    likes = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name='liked_posts', verbose_name='Лайки'
    )
    views = models.ManyToManyField(
        settings.AUTH_USER_MODEL, blank=True, related_name='viewed_posts', verbose_name='Просмотры'
    )
    reports = models.ManyToManyField(
        'blogs.ReportReason', blank=True, related_name='report_posts', verbose_name='Жалобы'
    )

    class Meta:
        verbose_name = 'Публикация'
        verbose_name_plural = 'Публикации'
        ordering = ['-date_added']

    def __str__(self):
        return self.title


class File(models.Model):
    post = models.ForeignKey(
        'blogs.BlogPost', on_delete=models.CASCADE, related_name='attachments', verbose_name='Публикация'
    )
    title = models.CharField(max_length=50, null=False, verbose_name='Заголовок файла')
    file_path = models.FileField(
        upload_to='post_files/%Y/%m/',
        null=True,
        blank=True,
        validators=[validate_attachment_extension, validate_attachment_size],
        verbose_name='Файл прикрепления',
    )
    created_at = models.DateTimeField(verbose_name='Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Файл'
        verbose_name_plural = 'Файлы'

    def __str__(self):
        return self.title


class Comment(models.Model):
    post = models.ForeignKey(
        'blogs.BlogPost', related_name='comments', on_delete=models.CASCADE, verbose_name='Публикация'
    )
    creator = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, verbose_name='Автор комментария'
    )
    text = models.TextField(max_length=2000, verbose_name='Текст комментария', blank=False, null=False)
    created_at = models.DateTimeField(verbose_name='Дата создания', auto_now_add=True)

    class Meta:
        verbose_name = 'Комментарий'
        verbose_name_plural = 'Комментарии'
        ordering = ['-created_at']

    def __str__(self):
        return self.text
