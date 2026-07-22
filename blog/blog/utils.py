"""博客工具函数"""
from django.contrib.auth.models import User


def get_author_profile():
    """获取博主（第一个用户）的资料"""
    try:
        author = User.objects.select_related('userprofile').first()
        if author and hasattr(author, 'userprofile'):
            return author, author.userprofile
        return author, None
    except Exception:
        return None, None
