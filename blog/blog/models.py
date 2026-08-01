import re
from django.db import models, transaction
from django.contrib.auth.models import User
from django.urls import reverse
from django.utils import timezone
from ckeditor_uploader.fields import RichTextUploadingField
from taggit.managers import TaggableManager


class Category(models.Model):
    """博客分类模型"""
    name = models.CharField('分类名称', max_length=100, unique=True)
    slug = models.SlugField('URL别名', max_length=100, unique=True)
    description = models.TextField('分类描述', blank=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    class Meta:
        verbose_name = '分类'
        verbose_name_plural = '分类'
        ordering = ['name']
    
    def __str__(self):
        return self.name
    
    def get_absolute_url(self):
        return reverse('blog:category_detail', kwargs={'slug': self.slug})


class Post(models.Model):
    """博客文章模型"""
    STATUS_CHOICES = [
        ('draft', '草稿'),
        ('published', '已发布'),
    ]
    
    title = models.CharField('标题', max_length=200)
    slug = models.SlugField('URL别名', max_length=200, unique=True)
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='作者')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='分类')
    excerpt = models.TextField('摘要', max_length=500, blank=True, help_text='文章摘要，如果为空将自动截取正文前200字符')
    content = RichTextUploadingField('正文')
    featured_image = models.ImageField('特色图片', upload_to='posts/images/', blank=True, null=True)
    status = models.CharField('状态', max_length=10, choices=STATUS_CHOICES, default='draft')
    is_featured = models.BooleanField('推荐文章', default=False)
    views = models.PositiveIntegerField('浏览次数', default=0)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    published_at = models.DateTimeField('发布时间', null=True, blank=True)
    
    # 标签管理
    tags = TaggableManager(verbose_name='标签', blank=True)
    
    # 点赞和收藏关系
    likes = models.ManyToManyField(User, through='PostLike', related_name='liked_posts', verbose_name='点赞用户')
    favorites = models.ManyToManyField(User, through='PostFavorite', related_name='favorite_posts', verbose_name='收藏用户')
    
    class Meta:
        verbose_name = '文章'
        verbose_name_plural = '文章'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at']),
            models.Index(fields=['status']),
            models.Index(fields=['is_featured']),
            models.Index(fields=['published_at']),
        ]
    
    def __str__(self):
        return self.title
    
    def get_absolute_url(self):
        return reverse('blog:post_detail', kwargs={'slug': self.slug})
    
    def save(self, *args, **kwargs):
        # 如果状态改为已发布且没有发布时间，设置发布时间
        if self.status == 'published' and not self.published_at:
            self.published_at = timezone.now()
        
        # 如果没有摘要，自动生成
        if not self.excerpt and self.content:
            # 移除HTML标签并截取前200字符
            clean_content = re.sub(r'<[^>]+>', '', self.content)
            self.excerpt = clean_content[:200] + '...' if len(clean_content) > 200 else clean_content
        
        super().save(*args, **kwargs)
    
    def get_previous_post(self):
        """获取上一篇文章"""
        return Post.objects.filter(
            status='published',
            published_at__lt=self.published_at
        ).order_by('-published_at').first()
    
    def get_next_post(self):
        """获取下一篇文章"""
        return Post.objects.filter(
            status='published',
            published_at__gt=self.published_at
        ).order_by('published_at').first()
    
    def get_like_count(self):
        """获取点赞数"""
        return self.likes.count()
    
    def get_favorite_count(self):
        """获取收藏数"""
        return self.favorites.count()
    
    def is_liked_by(self, user):
        """检查用户是否点赞"""
        if user.is_authenticated:
            return self.likes.filter(id=user.id).exists()
        return False
    
    def is_favorited_by(self, user):
        """检查用户是否收藏"""
        if user.is_authenticated:
            return self.favorites.filter(id=user.id).exists()
        return False
    
    def get_reading_time(self):
        """估算阅读时间（分钟）"""
        clean_content = re.sub(r'<[^>]+>', '', self.content)
        word_count = len(clean_content.split())
        return max(1, word_count // 200)
    
    def get_related_posts(self, limit=3):
        """获取相关文章"""
        # 基于标签和分类的相关文章推荐
        related_posts = Post.objects.filter(
            status='published'
        ).exclude(id=self.id)
        
        if self.category:
            related_posts = related_posts.filter(category=self.category)
        
        # 如果有标签，优先推荐相同标签的文章
        if self.tags.exists():
            tag_names = [tag.name for tag in self.tags.all()]
            related_posts = related_posts.filter(tags__name__in=tag_names).distinct()
        
        return related_posts.order_by('-views', '-published_at')[:limit]


class Comment(models.Model):
    """评论模型"""
    post = models.ForeignKey(Post, on_delete=models.CASCADE, related_name='comments', verbose_name='文章')
    author = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='评论者')
    content = models.TextField('评论内容')
    parent = models.ForeignKey('self', on_delete=models.CASCADE, null=True, blank=True, related_name='replies', verbose_name='父评论')
    is_approved = models.BooleanField('已审核', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    
    # 点赞关系
    likes = models.ManyToManyField(User, through='CommentLike', related_name='liked_comments', verbose_name='点赞用户')
    
    class Meta:
        verbose_name = '评论'
        verbose_name_plural = '评论'
        ordering = ['created_at']
    
    def __str__(self):
        return f'{self.author.username} 评论了 {self.post.title}'
    
    def get_like_count(self):
        """获取点赞数"""
        return self.likes.count()
    
    def is_liked_by(self, user):
        """检查用户是否点赞"""
        if user.is_authenticated:
            return self.likes.filter(id=user.id).exists()
        return False


class UserProfile(models.Model):
    """用户扩展信息"""
    user = models.OneToOneField(User, on_delete=models.CASCADE, verbose_name='用户')
    avatar = models.ImageField('头像', upload_to='avatars/', blank=True, null=True)
    bio = models.TextField('个人简介', max_length=500, blank=True)
    website = models.URLField('个人网站', blank=True)
    github = models.URLField('GitHub', blank=True)
    twitter = models.URLField('Twitter', blank=True)
    linkedin = models.URLField('LinkedIn', blank=True)
    location = models.CharField('所在地', max_length=100, blank=True)
    birth_date = models.DateField('生日', null=True, blank=True)
    phone = models.CharField('电话', max_length=20, blank=True)
    email_notifications = models.BooleanField('邮件通知', default=True)
    created_at = models.DateTimeField('创建时间', auto_now_add=True)
    updated_at = models.DateTimeField('更新时间', auto_now=True)
    
    class Meta:
        verbose_name = '用户资料'
        verbose_name_plural = '用户资料'
    
    def __str__(self):
        return f'{self.user.username} 的资料'
    
    def get_avatar_url(self):
        """获取头像URL"""
        if self.avatar:
            return self.avatar.url
        return '/static/images/avatar.jpg'
    
    def get_follower_count(self):
        """获取粉丝数"""
        return self.user.followers.count()
    
    def get_following_count(self):
        """获取关注数"""
        return self.user.following.count()
    
    def is_following(self, user):
        """检查是否关注某用户"""
        return self.user.following.filter(following=user).exists()


class SiteSettings(models.Model):
    """网站设置"""
    site_name = models.CharField('网站名称', max_length=100, default='张以勒 | 项目展示与技术记录')
    site_description = models.TextField('网站描述', max_length=500, blank=True)
    site_keywords = models.CharField('网站关键词', max_length=200, blank=True)
    site_logo = models.ImageField('网站Logo', upload_to='site/', blank=True, null=True)
    favicon = models.ImageField('网站图标', upload_to='site/', blank=True, null=True)
    footer_text = models.TextField('页脚文本', blank=True)
    analytics_code = models.TextField('统计代码', blank=True, help_text='Google Analytics等统计代码')
    is_active = models.BooleanField('启用', default=True)
    
    class Meta:
        verbose_name = '网站设置'
        verbose_name_plural = '网站设置'
    
    def __str__(self):
        return self.site_name
    
    def save(self, *args, **kwargs):
        # 使用事务确保只有一个活跃的设置
        if self.is_active:
            with transaction.atomic():
                SiteSettings.objects.filter(is_active=True).exclude(pk=self.pk).update(is_active=False)
                super().save(*args, **kwargs)
        else:
            super().save(*args, **kwargs)
    
    @classmethod
    def get_current(cls):
        """获取当前活跃的网站设置"""
        return cls.objects.filter(is_active=True).first()



class UserFollow(models.Model):
    """用户关注模型"""
    follower = models.ForeignKey(User, related_name='following', on_delete=models.CASCADE, verbose_name='关注者')
    following = models.ForeignKey(User, related_name='followers', on_delete=models.CASCADE, verbose_name='被关注者')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='关注时间')

    class Meta:
        verbose_name = '用户关注'
        verbose_name_plural = '用户关注'
        unique_together = ('follower', 'following')

    def __str__(self):
        return f'{self.follower.username} 关注 {self.following.username}'


class PostLike(models.Model):
    """文章点赞模型"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, verbose_name='文章')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='点赞时间')

    class Meta:
        verbose_name = '文章点赞'
        verbose_name_plural = '文章点赞'
        unique_together = ('user', 'post')

    def __str__(self):
        return f'{self.user.username} 点赞 {self.post.title}'


class PostFavorite(models.Model):
    """文章收藏模型"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, verbose_name='文章')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='收藏时间')

    class Meta:
        verbose_name = '文章收藏'
        verbose_name_plural = '文章收藏'
        unique_together = ('user', 'post')

    def __str__(self):
        return f'{self.user.username} 收藏 {self.post.title}'


class CommentLike(models.Model):
    """评论点赞模型"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    comment = models.ForeignKey(Comment, on_delete=models.CASCADE, verbose_name='评论')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='点赞时间')

    class Meta:
        verbose_name = '评论点赞'
        verbose_name_plural = '评论点赞'
        unique_together = ('user', 'comment')

    def __str__(self):
        return f'{self.user.username} 点赞评论'


class Notification(models.Model):
    """通知模型"""
    NOTIFICATION_TYPES = [
        ('comment', '新评论'),
        ('reply', '评论回复'),
        ('like', '点赞'),
        ('favorite', '收藏'),
        ('follow', '新关注'),
        ('post', '新文章'),
    ]

    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', verbose_name='接收者')
    sender = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sent_notifications', verbose_name='发送者')
    notification_type = models.CharField(max_length=20, choices=NOTIFICATION_TYPES, verbose_name='通知类型')
    title = models.CharField(max_length=200, verbose_name='标题')
    message = models.TextField(verbose_name='消息内容')
    link = models.URLField(blank=True, verbose_name='相关链接')
    is_read = models.BooleanField(default=False, verbose_name='是否已读')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='创建时间')

    class Meta:
        verbose_name = '通知'
        verbose_name_plural = '通知'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.recipient.username} - {self.title}'




class VisitorLog(models.Model):
    """访客日志模型"""
    ip_address = models.GenericIPAddressField(verbose_name='IP地址')
    user_agent = models.TextField(verbose_name='用户代理')
    referer = models.URLField(blank=True, verbose_name='来源页面')
    path = models.CharField(max_length=500, verbose_name='访问路径')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name='用户')
    session_key = models.CharField(max_length=40, verbose_name='会话ID')
    created_at = models.DateTimeField(auto_now_add=True, verbose_name='访问时间')

    class Meta:
        verbose_name = '访客日志'
        verbose_name_plural = '访客日志'
        ordering = ['-created_at']

    def __str__(self):
        return f'{self.ip_address} - {self.path}'


class ReadingProgress(models.Model):
    """阅读进度模型"""
    user = models.ForeignKey(User, on_delete=models.CASCADE, verbose_name='用户')
    post = models.ForeignKey(Post, on_delete=models.CASCADE, verbose_name='文章')
    progress = models.FloatField(default=0.0, verbose_name='阅读进度', help_text='0.0-1.0之间的值')
    last_position = models.IntegerField(default=0, verbose_name='最后阅读位置')
    updated_at = models.DateTimeField(auto_now=True, verbose_name='更新时间')

    class Meta:
        verbose_name = '阅读进度'
        verbose_name_plural = '阅读进度'
        unique_together = ('user', 'post')

    def __str__(self):
        return f'{self.user.username} - {self.post.title} ({self.progress:.1%})'

