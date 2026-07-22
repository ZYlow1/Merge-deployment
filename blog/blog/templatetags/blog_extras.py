# blog_extras.py - 自定义模板标签和过滤器
from django import template
from django.db.models import Count
from django.db import models
from ..models import Post, Category, Comment
from taggit.models import Tag

register = template.Library()


@register.simple_tag
def get_recent_posts(count=5):
    """获取最新文章"""
    posts = Post.objects.filter(status='published').select_related('author', 'category').order_by('-published_at')[:count]
    return posts


@register.simple_tag
def get_categories():
    """获取所有分类"""
    categories = Category.objects.annotate(
        post_count=Count('post', filter=models.Q(post__status='published'))
    ).filter(post_count__gt=0)
    return categories


@register.inclusion_tag('blog/widgets/popular_posts.html')
def get_popular_posts(count=5):
    """获取热门文章"""
    posts = Post.objects.filter(status='published').select_related('author').order_by('-views')[:count]
    return {'posts': posts}


@register.simple_tag
def get_tag_cloud(limit=20):
    """获取标签云"""
    tags = Tag.objects.annotate(
        post_count=Count('taggit_taggeditem_items')
    ).filter(post_count__gt=0).order_by('-post_count')[:limit]
    return tags


@register.simple_tag
def get_post_count():
    """获取文章总数"""
    return Post.objects.filter(status='published').count()


@register.simple_tag
def get_category_count():
    """获取分类总数"""
    return Category.objects.count()


@register.simple_tag
def get_tag_count():
    """获取标签总数"""
    return Tag.objects.count()


@register.simple_tag
def get_comment_count():
    """获取评论总数"""
    return Comment.objects.filter(is_approved=True).count()


@register.filter
def truncate_chars_html(value, length):
    """截取HTML内容并保持标签完整"""
    from django.utils.html import strip_tags
    clean_text = strip_tags(value)
    if len(clean_text) <= length:
        return value
    return clean_text[:length] + '...'

