from django import forms
from django.contrib.auth.password_validation import validate_password

from blog.validators import validate_avatar_size

from .models import User


class LoginForm(forms.Form):
    email = forms.EmailField(
        label='Email адрес',
        widget=forms.EmailInput(attrs={
            'class': 'form-control border-left-0',
            'placeholder': 'example@mail.com',
            'autocomplete': 'email',
            'autofocus': True,
        })
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control border-left-0',
            'placeholder': '••••••••',
            'autocomplete': 'current-password',
        })
    )


class RegisterForm(forms.Form):
    email = forms.EmailField(
        label='Email адрес',
        widget=forms.EmailInput(attrs={
            'class': 'form-control border-left-0',
            'placeholder': 'example@mail.com',
            'autocomplete': 'email',
            'autofocus': True,
        })
    )
    username = forms.CharField(
        max_length=50,
        label='Имя пользователя (Никнейм)',
        widget=forms.TextInput(attrs={
            'class': 'form-control border-left-0',
            'placeholder': 'alex_pro',
            'autocomplete': 'username',
        })
    )
    password = forms.CharField(
        label='Пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control border-left-0',
            'placeholder': 'Минимум 8 символов',
            'autocomplete': 'new-password',
        })
    )
    password_confirm = forms.CharField(
        label='Подтвердите пароль',
        widget=forms.PasswordInput(attrs={
            'class': 'form-control border-left-0',
            'placeholder': '••••••••',
            'autocomplete': 'new-password',
        })
    )

    def clean_email(self):
        email = self.cleaned_data['email']
        if User.objects.filter(email=email).exists():
            raise forms.ValidationError('Пользователь с таким Email уже зарегистрирован')
        return email

    def clean_username(self):
        username = self.cleaned_data['username']
        if User.objects.filter(username=username).exists():
            raise forms.ValidationError('Это имя пользователя уже занято')
        return username

    def clean_password(self):
        password = self.cleaned_data['password']
        # Пароль проверяется встроенными валидаторами Django
        validate_password(password)
        return password

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        if password and password_confirm and password != password_confirm:
            self.add_error('password_confirm', 'Пароли не совпадают')
        return cleaned_data


class UserForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('username', 'avatar')

        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'avatar': forms.FileInput(attrs={'class': 'form-control-file'}),
        }

    def clean_avatar(self):
        """Проверка аватара: тип проверяет ImageField (Pillow),
        допустимый размер — валидатор из blog.validators."""
        avatar = self.cleaned_data.get('avatar')
        if avatar:
            validate_avatar_size(avatar)
        return avatar
