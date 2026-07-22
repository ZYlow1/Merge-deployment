from django.db import models
from .models import SiteSettings, Category
from .utils import get_author_profile


def site_data(request):
    """提供网站数据和用户资料到所有模板"""
    # 分类数据供导航栏下拉菜单使用
    categories = Category.objects.annotate(
        post_count=models.Count('post', filter=models.Q(post__status='published'))
    ).filter(post_count__gt=0)

    context = {
        'site_settings': SiteSettings.get_current(),
        'categories': categories,
    }

    author, profile = get_author_profile()
    context['author_profile'] = profile

    return context
