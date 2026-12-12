from urllib.parse import urlsplit

from django.contrib import messages
from django.contrib.auth import authenticate, get_user_model, login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.password_validation import validate_password
from django.shortcuts import redirect, render
from django.utils.decorators import method_decorator
from django.views import View

from .forms import LoginForm, RegisterForm, UserForm

User = get_user_model()


def _safe_next_url(request):
    """Возврат на локальную страницу приложения после входа."""
    next_url = request.GET.get('next') or request.POST.get('next')
    if next_url and urlsplit(next_url).netloc == '' and next_url.startswith('/'):
        return next_url
    return None


class RegisterView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('posts-list')
        return render(request, 'users/register.html', {'form': RegisterForm()})

    def post(self, request):
        form = RegisterForm(data=request.POST)
        if form.is_valid():
            user = User.objects.create_user(
                email=form.cleaned_data['email'],
                username=form.cleaned_data['username'],
                password=form.cleaned_data['password'],
            )
            # После регистрации пользователь автоматически входит в систему
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно. Добро пожаловать!')
            return redirect('posts-list')

        return render(request, 'users/register.html', {'form': form})


class LoginView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('posts-list')
        return render(request, 'users/login.html', {'form': LoginForm()})

    def post(self, request):
        form = LoginForm(data=request.POST)
        if form.is_valid():
            user = authenticate(
                request,
                username=form.cleaned_data['email'],
                password=form.cleaned_data['password'],
            )
            if user is not None:
                login(request, user)
                messages.success(request, 'Вы вошли в систему.')
                # Возврат на страницу, с которой пользователь пришёл к входу
                next_url = _safe_next_url(request)
                return redirect(next_url if next_url else 'posts-list')

        return render(request, 'users/login.html', {
            'form': form,
            'error': 'Неверный email или пароль',
        })


@method_decorator(login_required, name='dispatch')
class ProfileView(View):
    def get(self, request):
        form = UserForm(instance=request.user)
        return render(request, 'users/profile.html', {
            'page_title': 'Профиль',
            'form': form,
            'user': request.user,
        })

    def post(self, request):
        form = UserForm(data=request.POST, files=request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлён.')
            return redirect('profile')
        return render(request, 'users/profile.html', {
            'page_title': 'Профиль',
            'form': form,
            'user': request.user,
        })

# Выход реализован встроенным представлением LogoutView (users/urls.py):
# POST-форма с CSRF-токеном завершает сеанс, GET возвращает 405,
# после выхода выполняется редирект на LOGOUT_REDIRECT_URL.

