"""访客日志中间件"""
from django.utils.deprecation import MiddlewareMixin
from .models import VisitorLog


class VisitorLogMiddleware(MiddlewareMixin):
    """记录每个请求到 VisitorLog"""

    def process_request(self, request):
        # 跳过静态文件请求
        path = request.path_info
        if path.startswith('/static/') or path.startswith('/media/') or path.startswith('/admin/'):
            return

        # 非空 User-Agent 才记录（避免爬虫/健康检查噪音）
        user_agent = request.META.get('HTTP_USER_AGENT', '')
        if not user_agent:
            return

        VisitorLog.objects.create(
            ip_address=request.META.get('REMOTE_ADDR', ''),
            user_agent=user_agent[:500] if len(user_agent) > 500 else user_agent,
            referer=request.META.get('HTTP_REFERER', '')[:500] if request.META.get('HTTP_REFERER', '') else '',
            path=path[:500] if len(path) > 500 else path,
            user=request.user if request.user.is_authenticated else None,
            session_key=request.session.session_key or '',
        )
