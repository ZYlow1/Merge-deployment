from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from blog.models import Category, Post, SiteSettings
import random


class Command(BaseCommand):
    help = '初始化博客示例数据'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear',
            action='store_true',
            help='清除现有数据后再创建示例数据',
        )

    def handle(self, *args, **options):
        if options['clear']:
            self.stdout.write('清除现有数据...')
            Post.objects.all().delete()
            Category.objects.all().delete()
            SiteSettings.objects.all().delete()

        # 创建网站设置
        site_settings, created = SiteSettings.objects.get_or_create(
            is_active=True,
            defaults={
                'site_name': '我的技术博客',
                'site_description': '分享技术心得，记录学习历程',
                'site_keywords': 'Django,Python,Web开发,技术博客',
                'footer_text': '© 2024 我的技术博客. 保留所有权利.',
            }
        )
        
        if created:
            self.stdout.write(
                self.style.SUCCESS('✓ 网站设置创建成功')
            )

        # 创建管理员用户（如果不存在）
        admin_user, created = User.objects.get_or_create(
            username='admin',
            defaults={
                'email': 'admin@example.com',
                'is_staff': True,
                'is_superuser': True,
                'first_name': '管理员',
            }
        )
        
        if created:
            admin_user.set_password('admin123')
            admin_user.save()
            self.stdout.write(
                self.style.SUCCESS('✓ 管理员用户创建成功 (用户名: admin, 密码: admin123)')
            )

        # 创建分类
        categories_data = [
            {'name': 'Python', 'slug': 'python', 'description': 'Python编程语言相关文章'},
            {'name': 'Django', 'slug': 'django', 'description': 'Django Web框架教程和技巧'},
            {'name': '前端开发', 'slug': 'frontend', 'description': 'HTML、CSS、JavaScript等前端技术'},
            {'name': '数据库', 'slug': 'database', 'description': '数据库设计和优化相关内容'},
            {'name': '服务器运维', 'slug': 'devops', 'description': '服务器配置和运维经验分享'},
        ]

        categories = []
        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                slug=cat_data['slug'],
                defaults=cat_data
            )
            categories.append(category)
            if created:
                self.stdout.write(f'✓ 分类 "{category.name}" 创建成功')

        # 创建示例文章
        posts_data = [
            {
                'title': 'Django博客系统开发指南',
                'slug': 'django-blog-development-guide',
                'content': '''
                <h2>前言</h2>
                <p>Django是一个高级的Python Web框架，它鼓励快速开发和干净、实用的设计。本文将介绍如何使用Django开发一个功能完整的博客系统。</p>
                
                <h2>项目准备</h2>
                <p>首先，我们需要创建一个新的Django项目：</p>
                <pre><code>django-admin startproject myblog
cd myblog
python manage.py startapp blog</code></pre>
                
                <h2>模型设计</h2>
                <p>博客系统的核心是文章模型，我们需要设计以下字段：</p>
                <ul>
                    <li>标题 (title)</li>
                    <li>内容 (content)</li>
                    <li>作者 (author)</li>
                    <li>创建时间 (created_at)</li>
                    <li>更新时间 (updated_at)</li>
                </ul>
                
                <h2>总结</h2>
                <p>通过本文的介绍，相信你已经对Django博客开发有了基本的了解。在实际开发中，还需要考虑更多的细节和功能。</p>
                ''',
                'excerpt': 'Django是一个高级的Python Web框架，本文将介绍如何使用Django开发一个功能完整的博客系统。',
                'category': 'django',
                'tags': ['Django', 'Python', 'Web开发'],
                'is_featured': True,
            },
            {
                'title': 'Python装饰器详解',
                'slug': 'python-decorators-explained',
                'content': '''
                <h2>什么是装饰器</h2>
                <p>装饰器是Python中一个非常强大的功能，它允许我们在不修改原函数代码的情况下，为函数添加新的功能。</p>
                
                <h2>基本语法</h2>
                <p>装饰器的基本语法如下：</p>
                <pre><code>def my_decorator(func):
    def wrapper():
        print("Something is happening before the function is called.")
        func()
        print("Something is happening after the function is called.")
    return wrapper

@my_decorator
def say_hello():
    print("Hello!")
</code></pre>
                
                <h2>实际应用</h2>
                <p>装饰器在实际开发中有很多应用场景，比如：</p>
                <ul>
                    <li>日志记录</li>
                    <li>性能测试</li>
                    <li>权限验证</li>
                    <li>缓存</li>
                </ul>
                ''',
                'excerpt': '装饰器是Python中一个非常强大的功能，本文详细介绍装饰器的使用方法和实际应用场景。',
                'category': 'python',
                'tags': ['Python', '装饰器', '编程技巧'],
                'is_featured': False,
            },
            {
                'title': '前端响应式设计最佳实践',
                'slug': 'responsive-design-best-practices',
                'content': '''
                <h2>响应式设计的重要性</h2>
                <p>随着移动设备的普及，响应式设计已经成为现代Web开发的标准。一个好的响应式设计能够在各种设备上提供良好的用户体验。</p>
                
                <h2>核心原则</h2>
                <p>响应式设计的核心原则包括：</p>
                <ol>
                    <li>移动优先</li>
                    <li>弹性布局</li>
                    <li>媒体查询</li>
                    <li>灵活的图片</li>
                </ol>
                
                <h2>CSS Grid和Flexbox</h2>
                <p>现代CSS布局技术如Grid和Flexbox为响应式设计提供了强大的支持：</p>
                <pre><code>.container {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
    gap: 20px;
}</code></pre>
                ''',
                'excerpt': '响应式设计已经成为现代Web开发的标准，本文介绍响应式设计的最佳实践和核心技术。',
                'category': 'frontend',
                'tags': ['CSS', '响应式设计', '前端开发'],
                'is_featured': True,
            },
            {
                'title': 'MySQL性能优化技巧',
                'slug': 'mysql-performance-optimization',
                'content': '''
                <h2>数据库性能的重要性</h2>
                <p>数据库性能直接影响应用程序的响应速度和用户体验。本文将介绍一些MySQL性能优化的实用技巧。</p>
                
                <h2>索引优化</h2>
                <p>合理使用索引是提高查询性能的关键：</p>
                <ul>
                    <li>为经常查询的字段创建索引</li>
                    <li>避免在小表上创建过多索引</li>
                    <li>使用复合索引优化多字段查询</li>
                </ul>
                
                <h2>查询优化</h2>
                <p>编写高效的SQL查询：</p>
                <pre><code>-- 使用EXPLAIN分析查询计划
EXPLAIN SELECT * FROM posts WHERE category_id = 1;

-- 避免SELECT *，只查询需要的字段
SELECT title, content FROM posts WHERE status = 'published';</code></pre>
                ''',
                'excerpt': '数据库性能直接影响应用程序的响应速度，本文介绍MySQL性能优化的实用技巧。',
                'category': 'database',
                'tags': ['MySQL', '数据库', '性能优化'],
                'is_featured': False,
            },
            {
                'title': 'Docker容器化部署实战',
                'slug': 'docker-deployment-guide',
                'content': '''
                <h2>Docker简介</h2>
                <p>Docker是一个开源的容器化平台，它可以帮助开发者将应用程序及其依赖打包到一个轻量级、可移植的容器中。</p>
                
                <h2>Dockerfile编写</h2>
                <p>创建一个简单的Dockerfile：</p>
                <pre><code>FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]</code></pre>
                
                <h2>Docker Compose</h2>
                <p>使用Docker Compose管理多容器应用：</p>
                <pre><code>version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    depends_on:
      - db
  
  db:
    image: mysql:8.0
    environment:
      MYSQL_DATABASE: blog
      MYSQL_ROOT_PASSWORD: password</code></pre>
                ''',
                'excerpt': 'Docker是一个开源的容器化平台，本文介绍如何使用Docker进行应用程序的容器化部署。',
                'category': 'devops',
                'tags': ['Docker', '容器化', '部署'],
                'is_featured': False,
            },
        ]

        for post_data in posts_data:
            # 获取分类
            category = Category.objects.get(slug=post_data['category'])
            
            # 创建文章
            post, created = Post.objects.get_or_create(
                slug=post_data['slug'],
                defaults={
                    'title': post_data['title'],
                    'content': post_data['content'],
                    'excerpt': post_data['excerpt'],
                    'author': admin_user,
                    'category': category,
                    'status': 'published',
                    'is_featured': post_data['is_featured'],
                    'published_at': timezone.now(),
                    'views': random.randint(10, 500),
                }
            )
            
            if created:
                # 批量添加标签
                post.tags.add(*post_data['tags'])
                
                self.stdout.write(f'✓ 文章 "{post.title}" 创建成功')

        self.stdout.write(
            self.style.SUCCESS('\n🎉 示例数据初始化完成！')
        )
        self.stdout.write('你现在可以：')
        self.stdout.write('1. 访问 http://localhost:8000 查看博客首页')
        self.stdout.write('2. 访问 http://localhost:8000/admin 进入管理后台')
        self.stdout.write('3. 使用 admin/admin123 登录管理后台')

