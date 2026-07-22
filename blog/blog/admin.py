from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import (
    Category, Post, Comment, UserProfile, SiteSettings,
    PostLike, PostFavorite, CommentLike, UserFollow,
    Notification, VisitorLog, ReadingProgress
)


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'post_count', 'created_at']
    list_filter = ['created_at']
    search_fields = ['name', 'description']
    prepopulated_fields = {'slug': ('name',)}
    
    def post_count(self, obj):
        count = obj.post_set.filter(status='published').count()
        return count
    post_count.short_description = '文章数量'


@admin.register(Post)
class PostAdmin(admin.ModelAdmin):
    list_display = ['title', 'author', 'category', 'status', 'is_featured', 'views', 'created_at', 'published_at']
    list_filter = ['status', 'is_featured', 'category', 'created_at', 'published_at']
    search_fields = ['title', 'content', 'excerpt']
    prepopulated_fields = {'slug': ('title',)}
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    
    fieldsets = (
        ('基本信息', {
            'fields': ('title', 'slug', 'author', 'category')
        }),
        ('内容', {
            'fields': ('excerpt', 'content', 'featured_image')
        }),
        ('发布设置', {
            'fields': ('status', 'is_featured', 'tags')
        }),
        ('统计信息', {
            'fields': ('views',),
            'classes': ('collapse',)
        })
    )
    
    def save_model(self, request, obj, form, change):
        if not change:  # 新建文章时自动设置作者
            obj.author = request.user
        super().save_model(request, obj, form, change)
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(author=request.user)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ['author', 'post', 'content_preview', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'created_at']
    search_fields = ['content', 'author__username', 'post__title']
    actions = ['approve_comments', 'disapprove_comments']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = '评论内容'
    
    def approve_comments(self, request, queryset):
        queryset.update(is_approved=True)
        self.message_user(request, f'已批准 {queryset.count()} 条评论')
    approve_comments.short_description = '批准选中的评论'
    
    def disapprove_comments(self, request, queryset):
        queryset.update(is_approved=False)
        self.message_user(request, f'已拒绝 {queryset.count()} 条评论')
    disapprove_comments.short_description = '拒绝选中的评论'


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'location', 'website']
    search_fields = ['user__username', 'user__email', 'bio']
    
    def get_queryset(self, request):
        qs = super().get_queryset(request)
        if request.user.is_superuser:
            return qs
        return qs.filter(user=request.user)


@admin.register(SiteSettings)
class SiteSettingsAdmin(admin.ModelAdmin):
    list_display = ['site_name', 'is_active']
    
    fieldsets = (
        ('基本设置', {
            'fields': ('site_name', 'site_description', 'site_keywords')
        }),
        ('视觉设置', {
            'fields': ('site_logo', 'favicon')
        }),
        ('其他设置', {
            'fields': ('footer_text', 'analytics_code', 'is_active')
        })
    )
    
    def has_add_permission(self, request):
        # 如果已经有设置，不允许添加新的
        return not SiteSettings.objects.exists()


# 自定义管理后台标题
admin.site.site_header = '个人博客管理后台'
admin.site.site_title = '博客管理'
admin.site.index_title = '欢迎使用博客管理系统'



@admin.register(PostLike)
class PostLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'post', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'post__title']
    readonly_fields = ['user', 'post', 'created_at']


@admin.register(PostFavorite)
class PostFavoriteAdmin(admin.ModelAdmin):
    list_display = ['user', 'post', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'post__title']
    readonly_fields = ['user', 'post', 'created_at']


@admin.register(CommentLike)
class CommentLikeAdmin(admin.ModelAdmin):
    list_display = ['user', 'comment', 'created_at']
    list_filter = ['created_at']
    search_fields = ['user__username', 'comment__content']
    readonly_fields = ['user', 'comment', 'created_at']


@admin.register(UserFollow)
class UserFollowAdmin(admin.ModelAdmin):
    list_display = ['follower', 'following', 'created_at']
    list_filter = ['created_at']
    search_fields = ['follower__username', 'following__username']
    readonly_fields = ['follower', 'following', 'created_at']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'sender', 'notification_type', 'title', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']
    search_fields = ['recipient__username', 'sender__username', 'title', 'message']
    actions = ['mark_as_read', 'mark_as_unread']
    
    def mark_as_read(self, request, queryset):
        queryset.update(is_read=True)
        self.message_user(request, f'已标记 {queryset.count()} 条通知为已读')
    mark_as_read.short_description = '标记为已读'
    
    def mark_as_unread(self, request, queryset):
        queryset.update(is_read=False)
        self.message_user(request, f'已标记 {queryset.count()} 条通知为未读')
    mark_as_unread.short_description = '标记为未读'


@admin.register(VisitorLog)
class VisitorLogAdmin(admin.ModelAdmin):
    list_display = ['ip_address', 'user', 'path', 'created_at']
    list_filter = ['created_at']
    search_fields = ['ip_address', 'user__username', 'path']
    readonly_fields = ['ip_address', 'user_agent', 'referer', 'path', 'user', 'session_key', 'created_at']
    
    def has_add_permission(self, request):
        return False  # 不允许手动添加访客日志
    
    def has_change_permission(self, request, obj=None):
        return False  # 不允许修改访客日志


@admin.register(ReadingProgress)
class ReadingProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'post', 'get_progress_display', 'updated_at']
    list_filter = ['updated_at']
    search_fields = ['user__username', 'post__title']
    readonly_fields = ['user', 'post', 'progress', 'last_position', 'updated_at']
    
    def get_progress_display(self, obj):
        return f'{obj.progress:.1%}'
    get_progress_display.short_description = '阅读进度'
    
    def has_add_permission(self, request):
        return False  # 不允许手动添加阅读进度

