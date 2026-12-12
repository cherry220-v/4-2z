from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .forms import AttachmentForm, BlogPostForm, CommentForm
from .models import BlogPost, File, Hashtag

POSTS_PER_PAGE = 10


def _annotated_posts(queryset):
    """Публикации со счётчиками лайков, комментариев и просмотров."""
    return (
        queryset.select_related('owner')
        .prefetch_related('hashtags', 'files')
        .annotate(
            likes_cnt=Count('likes', distinct=True),
            comments_cnt=Count('comments', distinct=True),
            views_cnt=Count('views', distinct=True),
        )
    )


def home(request):
    """Главная страница: все публикации, новые записи первыми."""
    posts = BlogPost.objects.order_by('-date_added')

    # Дополнительная возможность: поиск по заголовку и тексту
    query = request.GET.get('q', '').strip()
    if query:
        posts = posts.filter(Q(title__icontains=query) | Q(text__icontains=query))

    # Дополнительная возможность: пагинация
    paginator = Paginator(_annotated_posts(posts), POSTS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'blogs/posts_list.html', {
        'page_title': 'Главная',
        'posts': page_obj.object_list,
        'page_obj': page_obj,
        'query': query,
    })


def hashtag_posts(request, slug):
    """Публикации по хэштегу (дополнительная возможность)."""
    hashtag = get_object_or_404(Hashtag, slug=slug)

    posts = (
        BlogPost.objects.filter(hashtags=hashtag)
        .order_by('-date_added')
    )
    paginator = Paginator(_annotated_posts(posts), POSTS_PER_PAGE)
    page_obj = paginator.get_page(request.GET.get('page'))

    return render(request, 'blogs/posts_list.html', {
        'page_title': f'#{hashtag.text}',
        'hashtag': hashtag,
        'posts': page_obj.object_list,
        'page_obj': page_obj,
    })


def post_detail(request, post_id):
    """Отдельная страница публикации (рекомендуемая в задании)."""
    post = get_object_or_404(
        BlogPost.objects.select_related('owner').prefetch_related('hashtags', 'files'),
        id=post_id,
    )

    if request.method == 'POST':
        # Добавление комментария (дополнительная возможность)
        if not request.user.is_authenticated:
            return redirect('login')
        form = CommentForm(data=request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.post = post
            comment.creator = request.user
            comment.save()
            messages.success(request, 'Комментарий добавлен.')
            return redirect('post_detail', post_id=post.id)
    else:
        form = CommentForm() if request.user.is_authenticated else None

    # Учёт просмотров авторизованными пользователями (дополнительная возможность)
    if request.user.is_authenticated:
        post.views.add(request.user)

    comments = post.comments.select_related('creator')

    return render(request, 'blogs/post_detail.html', {
        'page_title': post.title,
        'post': post,
        'comment_form': form,
        'comments': comments,
        'attachment_form': AttachmentForm() if request.user == post.owner else None,
    })


@login_required
@require_POST
def post_add_file(request, post_id):
    """Прикрепление файла к публикации (дополнительная возможность).

    Проверка владельца: файл прикрепляется только к своей публикации,
    чужой ID возвращает 404. Тип и размер проверяются в AttachmentForm
    и валидаторами поля модели.
    """
    post = get_object_or_404(BlogPost, id=post_id, owner=request.user)

    form = AttachmentForm(data=request.POST, files=request.FILES)
    if form.is_valid():
        attachment = form.save(commit=False)
        attachment.post = post
        attachment.save()
        post.files.add(attachment)  # вложения выводятся через M2M files
        messages.success(request, 'Файл прикреплён к публикации.')
    else:
        for field_errors in form.errors.values():
            for error in field_errors:
                messages.error(request, error)

    return redirect('post_detail', post_id=post.id)


@login_required
@require_POST
def post_delete_file(request, file_id):
    """Удаление вложения — только владельцем публикации (чужой ID — 404)."""
    attachment = get_object_or_404(File, id=file_id, post__owner=request.user)

    post_id = attachment.post_id
    attachment.file_path.delete(save=False)  # удаляем и сам файл с диска
    attachment.delete()
    messages.success(request, 'Файл удалён.')

    return redirect('post_detail', post_id=post_id)


@login_required
def post_create(request):
    """Создание публикации — только после входа, автор назначается автоматически."""
    if request.method == 'POST':
        form = BlogPostForm(data=request.POST)
        if form.is_valid():
            new_post = form.save(commit=False)
            new_post.owner = request.user
            new_post.save()
            messages.success(request, 'Публикация создана.')
            return redirect('post_detail', post_id=new_post.id)
    else:
        form = BlogPostForm()

    return render(request, 'blogs/post_form.html', {
        'page_title': 'Новая публикация',
        'form': form,
        'is_create': True,
    })


@login_required
def post_edit(request, post_id):
    """Редактирование публикации — только её автору (чужая запись даёт 404)."""
    post = get_object_or_404(BlogPost, id=post_id, owner=request.user)

    if request.method == 'POST':
        form = BlogPostForm(data=request.POST, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'Изменения сохранены.')
            return redirect('post_detail', post_id=post.id)
    else:
        form = BlogPostForm(instance=post)

    return render(request, 'blogs/post_form.html', {
        'page_title': 'Редактирование публикации',
        'form': form,
        'post': post,
        'is_create': False,
    })


@login_required
def post_delete(request, post_id):
    """Удаление записи автором с подтверждением (дополнительная возможность)."""
    post = get_object_or_404(BlogPost, id=post_id, owner=request.user)

    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Публикация удалена.')
        return redirect('posts-list')

    return render(request, 'blogs/post_delete.html', {
        'page_title': 'Удаление публикации',
        'post': post,
    })


@login_required
@require_POST
def post_like(request, post_id):
    """Переключение лайка публикации (дополнительная возможность)."""
    post = get_object_or_404(BlogPost, id=post_id)

    if post.likes.filter(id=request.user.id).exists():
        post.likes.remove(request.user)
    else:
        post.likes.add(request.user)

    return redirect(request.POST.get('next') or 'posts-list')
