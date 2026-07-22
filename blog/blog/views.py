from django.shortcuts import render, get_object_or_404
from django.core.paginator import Paginator
from django.db.models import Q
from django.views.generic import ListView, DetailView
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.contrib.auth.models import User
from .models import Post, Category, Comment, SiteSettings, ReadingProgress, Notification, PostLike, PostFavorite, CommentLike, UserFollow
from taggit.models import Tag
import json
from django.db import models
from .utils import get_author_profile


class PostListView(ListView):
    """文章列表视图"""
    model = Post
    template_name = 'blog/post_list.html'
    context_object_name = 'posts'
    paginate_by = 10
    
    def get_queryset(self):
        return Post.objects.filter(status='published').select_related('author', 'category').prefetch_related('tags')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['featured_posts'] = Post.objects.filter(status='published', is_featured=True)[:3]
        
        # 获取关于我的数据（第一个用户的资料）
        author, user_profile = get_author_profile()
        context['author'] = author
        context['user_profile'] = user_profile
        
        # 获取最新评论
        context['latest_comments'] = Comment.objects.filter(
            is_approved=True
        ).select_related('author', 'post').order_by('-created_at')[:5]
        
        # 获取热门标签
        context['popular_tags'] = Tag.objects.all()[:10]
        
        # 获取文章归档（按月份分组）
        from django.db.models.functions import TruncMonth
        
        archives_qs = Post.objects.filter(
            status='published', published_at__isnull=False
        ).annotate(
            year_month=TruncMonth('published_at')
        ).values('year_month').annotate(
            count=models.Count('id')
        ).order_by('-year_month')[:10]
        
        context['archives'] = [
            {'year_month': f"{a['year_month'].year}年{a['year_month'].month}月", 'count': a['count']}
            for a in archives_qs
        ]
        
        return context


class PostDetailView(DetailView):
    """文章详情视图"""
    model = Post
    template_name = 'blog/post_detail.html'
    context_object_name = 'post'
    slug_field = 'slug'
    slug_url_kwarg = 'slug'
    
    def get_queryset(self):
        return Post.objects.filter(status='published').select_related('author', 'category').prefetch_related('tags')
    
    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        # 增加浏览次数
        obj.views += 1
        obj.save(update_fields=['views'])
        return obj
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        post = self.object  # 使用 self.object，避免重复调用 get_object()
        
        # 获取评论
        comments = Comment.objects.filter(
            post=post, 
            is_approved=True, 
            parent=None
        ).select_related('author').prefetch_related('replies')
        
        context['comments'] = comments
        context['previous_post'] = post.get_previous_post()
        context['next_post'] = post.get_next_post()
        context['related_posts'] = post.get_related_posts(limit=3)
        return context


class CategoryDetailView(ListView):
    """分类详情视图"""
    model = Post
    template_name = 'blog/category_detail.html'
    context_object_name = 'posts'
    paginate_by = 10
    
    def get_queryset(self):
        self.category = get_object_or_404(Category, slug=self.kwargs['slug'])
        return Post.objects.filter(
            status='published',
            category=self.category
        ).select_related('author', 'category').prefetch_related('tags')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['category'] = self.category
        return context


def search_view(request):
    """搜索视图"""
    query = request.GET.get('q', '')
    posts = []
    
    if query:
        posts = Post.objects.filter(
            Q(title__icontains=query) | 
            Q(content__icontains=query) | 
            Q(excerpt__icontains=query),
            status='published'
        ).select_related('author', 'category').prefetch_related('tags')
    
    paginator = Paginator(posts, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'posts': page_obj,
        'query': query,
    }
    
    return render(request, 'blog/search_results.html', context)


@login_required
@require_POST
def add_comment(request, post_slug):
    """添加评论"""
    post = get_object_or_404(Post, slug=post_slug, status='published')
    
    content = request.POST.get('content', '').strip()
    parent_id = request.POST.get('parent_id')
    
    if not content:
        return JsonResponse({
            'success': False,
            'message': '评论内容不能为空'
        })
    
    parent = None
    if parent_id:
        try:
            parent = Comment.objects.get(id=parent_id, post=post)
        except Comment.DoesNotExist:
            return JsonResponse({
                'success': False,
                'message': '父评论不存在'
            })
    
    comment = Comment.objects.create(
        post=post,
        author=request.user,
        content=content,
        parent=parent
    )
    
    # 创建通知
    if parent:
        # 回复评论
        if parent.author != request.user:
            Notification.objects.create(
                recipient=parent.author,
                sender=request.user,
                notification_type='reply',
                title=f'{request.user.username} 回复了你的评论',
                message=f'在《{post.title}》中回复了你的评论',
                link=post.get_absolute_url()
            )
    else:
        # 新评论
        if post.author != request.user:
            Notification.objects.create(
                recipient=post.author,
                sender=request.user,
                notification_type='comment',
                title=f'{request.user.username} 评论了你的文章',
                message=f'你的文章《{post.title}》收到了新评论',
                link=post.get_absolute_url()
            )
    
    return JsonResponse({
        'success': True,
        'message': '评论发表成功',
        'comment': {
            'id': comment.id,
            'author': comment.author.username,
            'content': comment.content,
            'created_at': comment.created_at.strftime('%Y-%m-%d %H:%M'),
            'like_count': 0,
            'is_liked': False
        }
    })


def tag_detail_view(request, tag_slug):
    """标签详情视图"""
    posts = Post.objects.filter(
        status='published',
        tags__name=tag_slug
    ).select_related('author', 'category').prefetch_related('tags')
    
    paginator = Paginator(posts, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    context = {
        'posts': page_obj,
        'tag_name': tag_slug,
    }
    
    return render(request, 'blog/tag_detail.html', context)


def archive_view(request):
    """归档视图"""
    posts = Post.objects.filter(status='published', published_at__isnull=False).select_related('author', 'category').order_by('-published_at')
    
    # 获取统计信息
    total_posts = Post.objects.filter(status='published').count()
    total_categories = Category.objects.count()
    total_tags = Tag.objects.count()
    total_comments = Comment.objects.filter(is_approved=True).count()
    
    context = {
        'posts': posts,
        'total_posts': total_posts,
        'total_categories': total_categories,
        'total_tags': total_tags,
        'total_comments': total_comments,
    }
    
    return render(request, 'blog/archive.html', context)


def about_view(request):
    """关于页面"""
    # 获取统计数据
    total_posts = Post.objects.filter(status='published').count()
    total_views = Post.objects.filter(status='published').aggregate(
        total_views=models.Sum('views')
    )['total_views'] or 0
    total_comments = Comment.objects.filter(is_approved=True).count()
    
    # 获取博主资料
    author, user_profile = get_author_profile()
    
    context = {
        'total_posts': total_posts,
        'total_views': total_views,
        'total_comments': total_comments,
        'author': author,
        'user_profile': user_profile,
    }
    return render(request, 'blog/about.html', context)



@login_required
@require_POST
def toggle_post_like(request, post_id):
    """切换文章点赞状态"""
    post = get_object_or_404(Post, id=post_id, status='published')
    
    try:
        like = PostLike.objects.get(user=request.user, post=post)
        like.delete()
        liked = False
        message = '取消点赞'
    except PostLike.DoesNotExist:
        PostLike.objects.create(user=request.user, post=post)
        liked = True
        message = '点赞成功'
        
        # 创建通知
        if post.author != request.user:
            Notification.objects.create(
                recipient=post.author,
                sender=request.user,
                notification_type='like',
                title=f'{request.user.username} 点赞了你的文章',
                message=f'你的文章《{post.title}》收到了新的点赞',
                link=post.get_absolute_url()
            )
    
    return JsonResponse({
        'success': True,
        'liked': liked,
        'like_count': post.get_like_count(),
        'message': message
    })


@login_required
@require_POST
def toggle_post_favorite(request, post_id):
    """切换文章收藏状态"""
    post = get_object_or_404(Post, id=post_id, status='published')
    
    try:
        favorite = PostFavorite.objects.get(user=request.user, post=post)
        favorite.delete()
        favorited = False
        message = '取消收藏'
    except PostFavorite.DoesNotExist:
        PostFavorite.objects.create(user=request.user, post=post)
        favorited = True
        message = '收藏成功'
        
        # 创建通知
        if post.author != request.user:
            Notification.objects.create(
                recipient=post.author,
                sender=request.user,
                notification_type='favorite',
                title=f'{request.user.username} 收藏了你的文章',
                message=f'你的文章《{post.title}》被收藏了',
                link=post.get_absolute_url()
            )
    
    return JsonResponse({
        'success': True,
        'favorited': favorited,
        'favorite_count': post.get_favorite_count(),
        'message': message
    })


@login_required
@require_POST
def toggle_comment_like(request, comment_id):
    """切换评论点赞状态"""
    comment = get_object_or_404(Comment, id=comment_id, is_approved=True)
    
    try:
        like = CommentLike.objects.get(user=request.user, comment=comment)
        like.delete()
        liked = False
        message = '取消点赞'
    except CommentLike.DoesNotExist:
        CommentLike.objects.create(user=request.user, comment=comment)
        liked = True
        message = '点赞成功'
        
        # 创建通知
        if comment.author != request.user:
            Notification.objects.create(
                recipient=comment.author,
                sender=request.user,
                notification_type='like',
                title=f'{request.user.username} 点赞了你的评论',
                message=f'你在《{comment.post.title}》的评论收到了点赞',
                link=comment.post.get_absolute_url()
            )
    
    return JsonResponse({
        'success': True,
        'liked': liked,
        'like_count': comment.get_like_count(),
        'message': message
    })


@login_required
@require_POST
def toggle_user_follow(request, user_id):
    """切换用户关注状态"""
    target_user = get_object_or_404(User, id=user_id)
    
    if target_user == request.user:
        return JsonResponse({
            'success': False,
            'message': '不能关注自己'
        })
    
    try:
        follow = UserFollow.objects.get(follower=request.user, following=target_user)
        follow.delete()
        following = False
        message = '取消关注'
    except UserFollow.DoesNotExist:
        UserFollow.objects.create(follower=request.user, following=target_user)
        following = True
        message = '关注成功'
        
        # 创建通知
        Notification.objects.create(
            recipient=target_user,
            sender=request.user,
            notification_type='follow',
            title=f'{request.user.username} 关注了你',
            message=f'你有了新的粉丝：{request.user.username}',
            link=f'/user/{request.user.username}/'
        )
    
    return JsonResponse({
        'success': True,
        'following': following,
        'message': message
    })


@login_required
def get_notifications(request):
    """获取用户通知"""
    notifications = Notification.objects.filter(
        recipient=request.user
    ).select_related('sender').order_by('-created_at')[:20]
    
    unread_count = notifications.filter(is_read=False).count()
    
    notification_list = []
    for notification in notifications:
        notification_list.append({
            'id': notification.id,
            'title': notification.title,
            'message': notification.message,
            'link': notification.link,
            'is_read': notification.is_read,
            'created_at': notification.created_at.strftime('%Y-%m-%d %H:%M'),
            'sender': notification.sender.username if notification.sender else '',
            'type': notification.notification_type
        })
    
    return JsonResponse({
        'success': True,
        'notifications': notification_list,
        'unread_count': unread_count
    })


@login_required
@require_POST
def mark_notification_read(request, notification_id):
    """标记通知为已读"""
    try:
        notification = Notification.objects.get(
            id=notification_id,
            recipient=request.user
        )
        notification.is_read = True
        notification.save()
        
        return JsonResponse({
            'success': True,
            'message': '标记成功'
        })
    except Notification.DoesNotExist:
        return JsonResponse({
            'success': False,
            'message': '通知不存在'
        })


@login_required
@require_POST
def mark_all_notifications_read(request):
    """标记所有通知为已读"""
    count = Notification.objects.filter(
        recipient=request.user,
        is_read=False
    ).update(is_read=True)
    
    return JsonResponse({
        'success': True,
        'message': f'已标记 {count} 条通知为已读'
    })


@require_POST
def save_reading_progress(request, post_id):
    """保存阅读进度"""
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'message': '请先登录'})
    
    post = get_object_or_404(Post, id=post_id, status='published')
    
    try:
        data = json.loads(request.body)
        progress = float(data.get('progress', 0))
        last_position = int(data.get('last_position', 0))
        
        # 限制进度值在0-1之间
        progress = max(0, min(1, progress))
        
        reading_progress, created = ReadingProgress.objects.get_or_create(
            user=request.user,
            post=post,
            defaults={'progress': progress, 'last_position': last_position}
        )
        
        if not created:
            reading_progress.progress = progress
            reading_progress.last_position = last_position
            reading_progress.save()
        
        return JsonResponse({
            'success': True,
            'message': '阅读进度已保存'
        })
    except (ValueError, json.JSONDecodeError):
        return JsonResponse({
            'success': False,
            'message': '数据格式错误'
        })


def get_reading_progress(request, post_id):
    """获取阅读进度"""
    if not request.user.is_authenticated:
        return JsonResponse({'success': False, 'progress': 0})
    
    post = get_object_or_404(Post, id=post_id, status='published')
    
    try:
        reading_progress = ReadingProgress.objects.get(
            user=request.user,
            post=post
        )
        return JsonResponse({
            'success': True,
            'progress': reading_progress.progress,
            'last_position': reading_progress.last_position
        })
    except ReadingProgress.DoesNotExist:
        return JsonResponse({
            'success': True,
            'progress': 0,
            'last_position': 0
        })

