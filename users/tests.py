from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse

User = get_user_model()

VALID_PASSWORD = 'Str0ng!Passw0rd'


class RegistrationTests(TestCase):
    """Регистрация пользователей."""

    def test_register_page_accessible(self):
        response = self.client.get(reverse('register'))
        self.assertEqual(response.status_code, 200)

    def test_registration_creates_user_and_logs_in(self):
        """Зарегистрированный пользователь создаётся и автоматически входит."""
        response = self.client.post(reverse('register'), {
            'email': 'newbie@example.com',
            'username': 'newbie',
            'password': VALID_PASSWORD,
            'password_confirm': VALID_PASSWORD,
        })
        self.assertEqual(response.status_code, 302)
        user = User.objects.get(email='newbie@example.com')
        self.assertEqual(user.username, 'newbie')

        # После регистрации пользователь видит своё имя на страницах приложения
        response = self.client.get(reverse('posts-list'))
        self.assertContains(response, 'newbie')

    def test_registration_rejects_mismatched_passwords(self):
        response = self.client.post(reverse('register'), {
            'email': 'newbie@example.com',
            'username': 'newbie',
            'password': VALID_PASSWORD,
            'password_confirm': 'ДругойПароль123!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(email='newbie@example.com').exists())

    def test_registration_rejects_duplicate_email(self):
        User.objects.create_user(
            email='taken@example.com', username='taken', password=VALID_PASSWORD
        )
        response = self.client.post(reverse('register'), {
            'email': 'taken@example.com',
            'username': 'another',
            'password': VALID_PASSWORD,
            'password_confirm': VALID_PASSWORD,
        })
        self.assertEqual(response.status_code, 200)
        self.assertFalse(User.objects.filter(username='another').exists())


class LoginLogoutTests(TestCase):
    """Вход и выход (выход выполняется только методом POST)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password=VALID_PASSWORD,
        )

    def test_login_page_accessible(self):
        response = self.client.get(reverse('login'))
        self.assertEqual(response.status_code, 200)

    def test_login_with_valid_credentials(self):
        response = self.client.post(reverse('login'), {
            'email': 'member@example.com',
            'password': VALID_PASSWORD,
        })
        self.assertEqual(response.status_code, 302)

        # После входа пользователь возвращается на страницу приложения
        response = self.client.get(reverse('posts-list'))
        self.assertContains(response, 'member')

    def test_login_with_invalid_credentials_fails(self):
        response = self.client.post(reverse('login'), {
            'email': 'member@example.com',
            'password': 'НеверныйПароль123!',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Неверный email или пароль')

    def _login(self):
        self.client.login(email='member@example.com', password=VALID_PASSWORD)

    def test_logout_via_post_ends_session(self):
        self._login()
        response = self.client.post(reverse('logout'))
        self.assertEqual(response.status_code, 302)

        # Сеанс завершён: защищённая страница снова требует входа
        response = self.client.get(reverse('post_create'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/users/login/', response['Location'])

    def test_logout_via_get_does_not_log_out(self):
        """GET-запрос к URL выхода не завершает сеанс."""
        self._login()
        response = self.client.get(reverse('logout'))
        self.assertEqual(response.status_code, 405)

        # Пользователь остался в системе
        response = self.client.get(reverse('post_create'))
        self.assertEqual(response.status_code, 200)


class ProfileTests(TestCase):
    """Профиль доступен только после входа."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password=VALID_PASSWORD,
        )

    def test_profile_requires_login(self):
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 302)
        self.assertIn('/users/login/', response['Location'])

    def test_profile_shows_for_logged_in_user(self):
        self.client.login(email='member@example.com', password=VALID_PASSWORD)
        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'member')


class AvatarUploadTests(TestCase):
    """Аватар профиля: ImageField проверяет тип (Pillow),
    валидатор — допустимый размер (не больше 2 МБ)."""

    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            email='member@example.com',
            username='member',
            password=VALID_PASSWORD,
        )

    def _bmp_file(self, size_px):
        """Настоящее изображение в формате BMP (без сжатия) заданного размера."""
        from PIL import Image
        buffer = BytesIO()
        Image.new('RGB', (size_px, size_px), color=(120, 140, 160)).save(buffer, format='BMP')
        buffer.seek(0)
        return SimpleUploadedFile('avatar.bmp', buffer.getvalue(), content_type='image/bmp')

    def test_valid_small_avatar_accepted(self):
        self.client.login(email='member@example.com', password=VALID_PASSWORD)
        response = self.client.post(reverse('profile'), {
            'username': 'member',
            'avatar': self._bmp_file(8),
        })
        self.assertEqual(response.status_code, 302)
        self.user.refresh_from_db()
        self.assertTrue(self.user.avatar)
        self.user.avatar.delete(save=False)

    def test_oversized_avatar_rejected(self):
        self.client.login(email='member@example.com', password=VALID_PASSWORD)
        # BMP 1500x1500 без сжатия занимает ~6.75 МБ — больше лимита 2 МБ
        response = self.client.post(reverse('profile'), {
            'username': 'member',
            'avatar': self._bmp_file(1500),
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'слишком большой')
        self.user.refresh_from_db()
        self.assertFalse(self.user.avatar)

    def test_non_image_file_rejected(self):
        self.client.login(email='member@example.com', password=VALID_PASSWORD)
        response = self.client.post(reverse('profile'), {
            'username': 'member',
            'avatar': SimpleUploadedFile(
                'not_image.txt', 'это не картинка'.encode('utf-8'), content_type='text/plain'
            ),
        }, follow=True)
        self.assertEqual(response.status_code, 200)
        self.user.refresh_from_db()
        self.assertFalse(self.user.avatar)
