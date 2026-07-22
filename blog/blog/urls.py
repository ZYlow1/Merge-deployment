from django.urls import path
from . import views
from django.contrib.auth.views import LogoutView

app_name = 'blog'

urlpatterns = [
    # 首页
    path('', views.PostListView.as_view(), name='post_list'),
    
    # 文章详情
    path('post/<slug:slug>/', views.PostDetailView.as_view(), name='post_detail'),
    
    # 分类
    path('category/<slug:slug>/', views.CategoryDetailView.as_view(), name='category_detail'),
    
    # 标签
    path('tag/<str:tag_slug>/', views.tag_detail_view, name='tag_detail'),
    
    # 搜索
    path('search/', views.search_view, name='search'),
    
    # 归档
    path('archive/', views.archive_view, name='archive'),
    
    # 关于
    path('about/', views.about_view, name='about'),
    
    # 评论
    path('comment/add/<slug:post_slug>/', views.add_comment, name='add_comment'),
    
    # AJAX接口
    path('ajax/post/<int:post_id>/like/', views.toggle_post_like, name='toggle_post_like'),
    path('ajax/post/<int:post_id>/favorite/', views.toggle_post_favorite, name='toggle_post_favorite'),
    path('ajax/comment/<int:comment_id>/like/', views.toggle_comment_like, name='toggle_comment_like'),
    path('ajax/user/<int:user_id>/follow/', views.toggle_user_follow, name='toggle_user_follow'),
    path('ajax/notifications/', views.get_notifications, name='get_notifications'),
    path('ajax/notification/<int:notification_id>/read/', views.mark_notification_read, name='mark_notification_read'),
    path('ajax/notifications/read-all/', views.mark_all_notifications_read, name='mark_all_notifications_read'),
    path('ajax/post/<int:post_id>/progress/save/', views.save_reading_progress, name='save_reading_progress'),
    path('ajax/post/<int:post_id>/progress/get/', views.get_reading_progress, name='get_reading_progress'),
    path('logout/', LogoutView.as_view(), name='logout'),
]

