from datetime import timedelta

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import BlogPost, File

User = get_user_model()

VALID_PASSWORD = 'Str0ng!Passw0rd'


class HomeViewTests(TestCase):
    """Главная страница: чтение без входа, порядок записей, пустое состояние."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='author@example.com',
            username='author',
            password=VALID_PASSWORD,
        )

    def _create_post(self, title, text='Текст публикации'):
        return BlogPost.objects.create(title=title, text=text, owner=self.user)

    def test_home_accessible_without_login(self):
        """Чтение публикаций доступно без входа, видны заголовок и автор."""
        post = self._create_post('Публичная запись')
        response = self.client.get(reverse('posts-list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, post.title)
        self.assertContains(response, self.user.username)

    def test_home_shows_posts_newest_first(self):
        """Публикации выводятся новыми первыми (-date_added)."""
        old_post = self._create_post('Старая запись')
        new_post = self._create_post('Свежая запись')
        BlogPost.objects.filter(id=old_post.id).update(
            date_added=timezone.now() - timedelta(hours=24)
        )

        response = self.client.get(reverse('posts-list'))
        html = response.content.decode()
        self.assertLess(html.find('Свежая запись'), html.find('Старая запись'))

    def test_home_empty_state_message(self):
        """Если записей нет — понятное сообщение вместо пустой страницы."""
        response = self.client.get(reverse('posts-list'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'пока нет')

    def test_anonymous_sees_no_create_button(self):
        """Анонимный посетитель не видит кнопку создания публикации."""
        self._create_post('Запись для проверки')
        response = self.client.get(reverse('posts-list'))
        self.assertNotContains(response, reverse('post_create'))


class PostCreateTests(TestCase):
    """Создание публикации: доступ после входа и автоматический автор."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='creator@example.com',
            username='creator',
            password=VALID_PASSWORD,
        )

    def test_create_page_redirects_anonymous(self):
        """Анонимный пользователь не открывает форму создания."""
        response = self.client.get(reverse('post_create'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/users/login/', response['Location'])

    def test_create_page_available_after_login(self):
        """Вошедший пользователь видит форму создания."""
        self.client.login(email='creator@example.com', password=VALID_PASSWORD)
        response = self.client.get(reverse('post_create'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '<form')

    def test_author_assigned_automatically(self):
        """Автор новой публикации назначается автоматически (в представлении)."""
        self.client.login(email='creator@example.com', password=VALID_PASSWORD)
        response = self.client.post(reverse('post_create'), {
            'title': 'Новая публикация',
            'text': 'Текст новой публикации',
        })
        self.assertEqual(response.status_code, 302)
        post = BlogPost.objects.get(title='Новая публикация')
        self.assertEqual(post.owner, self.user)
        self.assertIsNotNone(post.date_added)

    def test_new_post_shown_first_on_home(self):
        """После создания новая публикация показывается первой."""
        old_post = BlogPost.objects.create(
            title='Прежняя публикация', text='Текст', owner=self.user
        )
        BlogPost.objects.filter(id=old_post.id).update(
            date_added=timezone.now() - timedelta(hours=24)
        )
        self.client.login(email='creator@example.com', password=VALID_PASSWORD)
        self.client.post(reverse('post_create'), {
            'title': 'Самая свежая',
            'text': 'Текст',
        })
        response = self.client.get(reverse('posts-list'))
        html = response.content.decode()
        self.assertLess(html.find('Самая свежая'), html.find('Прежняя публикация'))


class PostEditTests(TestCase):
    """Редактирование: автору можно, чужую запись нельзя."""

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email='owner@example.com',
            username='owner',
            password=VALID_PASSWORD,
        )
        cls.stranger = User.objects.create_user(
            email='stranger@example.com',
            username='stranger',
            password=VALID_PASSWORD,
        )
        cls.post = BlogPost.objects.create(
            title='Чья-то публикация',
            text='Первоначальный текст',
            owner=cls.owner,
        )

    def test_owner_can_edit_own_post(self):
        """Автор может открыть форму и сохранить изменения."""
        self.client.login(email='owner@example.com', password=VALID_PASSWORD)
        response = self.client.get(reverse('post_edit', args=[self.post.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Чья-то публикация')

        response = self.client.post(reverse('post_edit', args=[self.post.id]), {
            'title': 'Обновлённый заголовок',
            'text': 'Изменённый текст',
        })
        self.assertEqual(response.status_code, 302)
        self.post.refresh_from_db()
        self.assertEqual(self.post.text, 'Изменённый текст')
        # Автор не может быть изменён через форму редактирования
        self.assertEqual(self.post.owner, self.owner)

    def test_stranger_gets_404_on_foreign_post_edit(self):
        """Ручной переход к URL редактирования чужой записи возвращает 404."""
        self.client.login(email='stranger@example.com', password=VALID_PASSWORD)
        get_response = self.client.get(reverse('post_edit', args=[self.post.id]))
        post_response = self.client.post(reverse('post_edit', args=[self.post.id]), {
            'title': 'Взломано',
            'text': 'Взломано',
        })
        self.assertEqual(get_response.status_code, 404)
        self.assertEqual(post_response.status_code, 404)
        self.post.refresh_from_db()
        self.assertEqual(self.post.text, 'Первоначальный текст')

    def test_anonymous_gets_redirect_on_edit(self):
        """Анонимный пользователь при переходе к редактированию попадает на вход."""
        response = self.client.get(reverse('post_edit', args=[self.post.id]))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/users/login/', response['Location'])

    def test_edit_link_hidden_for_foreign_post(self):
        """Ссылка редактирования не показывается для чужой записи."""
        self.client.login(email='stranger@example.com', password=VALID_PASSWORD)
        response = self.client.get(reverse('posts-list'))
        self.assertNotContains(response, reverse('post_edit', args=[self.post.id]))

    def test_edit_link_shown_for_owner(self):
        """Автор видит ссылку редактирования своей записи на главной."""
        self.client.login(email='owner@example.com', password=VALID_PASSWORD)
        response = self.client.get(reverse('posts-list'))
        self.assertContains(response, reverse('post_edit', args=[self.post.id]))


class PostNotFoundTests(TestCase):
    """Отсутствующий ID возвращает 404, а не 500."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='author@example.com',
            username='author',
            password=VALID_PASSWORD,
        )

    def test_missing_post_detail_returns_404(self):
        response = self.client.get(reverse('post_detail', args=[999]))
        self.assertEqual(response.status_code, 404)

    def test_missing_post_edit_returns_404(self):
        self.client.login(email='author@example.com', password=VALID_PASSWORD)
        response = self.client.get(reverse('post_edit', args=[999]))
        self.assertEqual(response.status_code, 404)

    def test_missing_post_delete_returns_404(self):
        self.client.login(email='author@example.com', password=VALID_PASSWORD)
        response = self.client.get(reverse('post_delete', args=[999]))
        self.assertEqual(response.status_code, 404)


class PostDetailTests(TestCase):
    """Отдельная страница публикации и комментарии."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='author@example.com',
            username='author',
            password=VALID_PASSWORD,
        )
        cls.post = BlogPost.objects.create(
            title='Подробная запись',
            text='Полный текст записи',
            owner=cls.user,
        )

    def test_detail_accessible_without_login(self):
        response = self.client.get(reverse('post_detail', args=[self.post.id]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Полный текст записи')

    def test_comment_created_by_logged_in_user(self):
        self.client.login(email='author@example.com', password=VALID_PASSWORD)
        response = self.client.post(reverse('post_detail', args=[self.post.id]), {
            'text': 'Отличная запись!',
        })
        self.assertEqual(response.status_code, 302)
        comment = self.post.comments.get()
        self.assertEqual(comment.creator, self.user)


class HashtagTests(TestCase):
    """Страница публикаций по хэштегу (дополнительная возможность)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='author@example.com',
            username='author',
            password=VALID_PASSWORD,
        )
        from .models import Hashtag
        cls.hashtag = Hashtag.objects.create(text='django', slug='django')
        cls.post = BlogPost.objects.create(
            title='Запись с хэштегом', text='Текст', owner=cls.user
        )
        cls.post.hashtags.add(cls.hashtag)

    def test_hashtag_page_shows_related_posts(self):
        response = self.client.get(reverse('hashtag-posts', args=['django']))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Запись с хэштегом')


class PostFileTests(TestCase):
    """Загрузка вложений: проверки владельца, типа и размера файла.

    Требование задания: у загружаемых файлов должны быть проверки
    владельца, типа и допустимого размера.
    """

    @classmethod
    def setUpTestData(cls):
        cls.owner = User.objects.create_user(
            email='owner@example.com', username='owner', password=VALID_PASSWORD,
        )
        cls.stranger = User.objects.create_user(
            email='stranger@example.com', username='stranger', password=VALID_PASSWORD,
        )
        cls.post = BlogPost.objects.create(
            title='Публикация с файлами', text='Текст', owner=cls.owner,
        )

    def tearDown(self):
        # Не оставлять загруженные в тестах файлы в каталоге media
        for attachment in File.objects.all():
            attachment.file_path.delete(save=False)

    def _upload_url(self):
        return reverse('post_add_file', args=[self.post.id])

    def _text_file(self, name='note.txt', content=None):
        if content is None:
            content = 'Текстовый файл для проверки'.encode('utf-8')
        return SimpleUploadedFile(name, content, content_type='text/plain')

    def test_owner_can_attach_file(self):
        """Владелец прикрепляет файл к своей публикации."""
        self.client.login(email='owner@example.com', password=VALID_PASSWORD)
        response = self.client.post(self._upload_url(), {
            'title': 'Заметка',
            'file_path': self._text_file(),
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.post.files.count(), 1)
        attachment = self.post.files.get()
        self.assertEqual(attachment.title, 'Заметка')
        self.assertEqual(attachment.post, self.post)
        self.assertTrue(attachment.file_path.name)

    def test_detail_page_shows_upload_form_for_owner(self):
        """Владелец видит форму загрузки файла на странице публикации."""
        self.client.login(email='owner@example.com', password=VALID_PASSWORD)
        response = self.client.get(reverse('post_detail', args=[self.post.id]))
        self.assertContains(response, 'enctype="multipart/form-data"')
        self.assertContains(response, self._upload_url())

    def test_stranger_cannot_attach_file_to_foreign_post(self):
        """Не владелец получает 404 — файл нельзя прикрепить к чужой публикации."""
        self.client.login(email='stranger@example.com', password=VALID_PASSWORD)
        response = self.client.post(self._upload_url(), {
            'title': 'Попытка',
            'file_path': self._text_file(),
        })
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.post.files.count(), 0)

    def test_anonymous_cannot_attach_file(self):
        """Анонимный пользователь попадает на страницу входа."""
        response = self.client.post(self._upload_url(), {
            'title': 'Аноним',
            'file_path': self._text_file(),
        })
        self.assertEqual(response.status_code, 302)
        self.assertIn('/users/login/', response['Location'])
        self.assertEqual(self.post.files.count(), 0)

    def test_oversized_file_rejected(self):
        """Файл больше 5 МБ отклоняется (проверка размера)."""
        self.client.login(email='owner@example.com', password=VALID_PASSWORD)
        big = SimpleUploadedFile(
            'big.txt', b'x' * (5 * 1024 * 1024 + 1), content_type='text/plain'
        )
        response = self.client.post(self._upload_url(), {
            'title': 'Большой файл', 'file_path': big,
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'слишком большой')
        self.assertEqual(self.post.files.count(), 0)

    def test_disallowed_file_type_rejected(self):
        """Файл с расширением вне белого списка отклоняется (проверка типа)."""
        self.client.login(email='owner@example.com', password=VALID_PASSWORD)
        evil = SimpleUploadedFile(
            'script.exe', b'MZ fake executable', content_type='application/x-msdownload'
        )
        response = self.client.post(self._upload_url(), {
            'title': 'Вредный файл', 'file_path': evil,
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Недопустимый тип файла')
        self.assertEqual(self.post.files.count(), 0)

    def test_owner_can_delete_attachment(self):
        """Владелец удаляет своё вложение вместе с файлом на диске."""
        attachment = File.objects.create(
            post=self.post,
            title='К удалению',
            file_path=SimpleUploadedFile('del.txt', b'x', content_type='text/plain'),
        )
        self.post.files.add(attachment)

        self.client.login(email='owner@example.com', password=VALID_PASSWORD)
        response = self.client.post(reverse('post_delete_file', args=[attachment.id]))
        self.assertEqual(response.status_code, 302)
        self.assertEqual(File.objects.count(), 0)
        self.assertEqual(self.post.files.count(), 0)

    def test_stranger_cannot_delete_foreign_attachment(self):
        """Не владелец получает 404 при попытке удалить чужое вложение."""
        attachment = File.objects.create(post=self.post, title='Чужой файл')
        self.post.files.add(attachment)

        self.client.login(email='stranger@example.com', password=VALID_PASSWORD)
        response = self.client.post(reverse('post_delete_file', args=[attachment.id]))
        self.assertEqual(response.status_code, 404)
        self.assertEqual(File.objects.count(), 1)
