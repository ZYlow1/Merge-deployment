// 主要JavaScript功能
document.addEventListener('DOMContentLoaded', function() {
    // 初始化所有功能
    initScrollToTop();
    initSearchEnhancements();
    initCommentSystem();
    initImageLazyLoading();
    initSmoothScrolling();
    initThemeToggle();
    initReadingProgress();

    // 初始化 AOS（已从 base.html 初始化，这里只做后备配置）
    if (typeof AOS !== 'undefined') {
        AOS.refresh(); // 刷新 AOS 以检测动态内容
    }
});

// 返回顶部按钮
function initScrollToTop() {
    // 创建返回顶部按钮
    const scrollTopBtn = document.createElement('button');
    scrollTopBtn.innerHTML = '<i class="fas fa-arrow-up"></i>';
    scrollTopBtn.className = 'scroll-top-btn';
    scrollTopBtn.setAttribute('aria-label', '返回顶部');
    document.body.appendChild(scrollTopBtn);

    // 滚动事件监听（使用节流）
    window.addEventListener('scroll', function() {
        if (window.pageYOffset > 300) {
            scrollTopBtn.classList.add('show');
        } else {
            scrollTopBtn.classList.remove('show');
        }
    });

    // 点击事件
    scrollTopBtn.addEventListener('click', function() {
        window.scrollTo({
            top: 0,
            behavior: 'smooth'
        });
    });
}

// 搜索增强功能
function initSearchEnhancements() {
    const searchInput = document.querySelector('input[name="q"]');
    if (!searchInput) return;

    // 搜索建议功能（简单实现）
    let searchTimeout;
    searchInput.addEventListener('input', function() {
        clearTimeout(searchTimeout);
        const query = this.value.trim();
        
        if (query.length > 2) {
            searchTimeout = setTimeout(() => {
                // 这里可以添加AJAX搜索建议功能
                console.log('搜索建议:', query);
            }, 300);
        }
    });

    // 搜索历史记录
    const searchHistory = JSON.parse(localStorage.getItem('searchHistory') || '[]');
    
    searchInput.addEventListener('focus', function() {
        if (searchHistory.length > 0) {
            showSearchHistory(this, searchHistory);
        }
    });

    // 保存搜索历史
    const searchForm = searchInput.closest('form');
    if (searchForm) {
        searchForm.addEventListener('submit', function() {
            const query = searchInput.value.trim();
            if (query && !searchHistory.includes(query)) {
                searchHistory.unshift(query);
                if (searchHistory.length > 5) {
                    searchHistory.pop();
                }
                localStorage.setItem('searchHistory', JSON.stringify(searchHistory));
            }
        });
    }
}

// 显示搜索历史
function showSearchHistory(input, history) {
    // 移除现有的历史记录下拉框
    const existingDropdown = document.querySelector('.search-history-dropdown');
    if (existingDropdown) {
        existingDropdown.remove();
    }

    if (history.length === 0) return;

    const dropdown = document.createElement('div');
    dropdown.className = 'search-history-dropdown';
    dropdown.innerHTML = `
        <div class="search-history-header">搜索历史</div>
        ${history.map(item => `
            <div class="search-history-item" data-query="${item}">
                <i class="fas fa-history"></i> ${item}
            </div>
        `).join('')}
    `;

    // 定位下拉框
    const inputGroup = input.closest('.input-group');
    if (inputGroup) {
        inputGroup.style.position = 'relative';
        inputGroup.appendChild(dropdown);
    }

    // 点击历史记录项
    dropdown.addEventListener('click', function(e) {
        const item = e.target.closest('.search-history-item');
        if (item) {
            const query = item.dataset.query;
            input.value = query;
            dropdown.remove();
            input.closest('form').submit();
        }
    });

    // 点击外部关闭
    document.addEventListener('click', function(e) {
        if (!input.contains(e.target) && !dropdown.contains(e.target)) {
            dropdown.remove();
        }
    }, { once: true });
}

// 评论系统增强
function initCommentSystem() {
    // 评论回复功能
    const replyButtons = document.querySelectorAll('.comment-reply-btn');
    replyButtons.forEach(button => {
        button.addEventListener('click', function() {
            const commentId = this.dataset.commentId;
            showReplyForm(commentId);
        });
    });

    // AJAX评论提交
    const commentForm = document.querySelector('#comment-form');
    if (commentForm) {
        commentForm.addEventListener('submit', function(e) {
            e.preventDefault();
            submitComment(this);
        });
    }
}

// 显示回复表单
function showReplyForm(commentId) {
    // 移除现有的回复表单
    const existingForm = document.querySelector('.reply-form');
    if (existingForm) {
        existingForm.remove();
    }

    const comment = document.querySelector(`[data-comment-id="${commentId}"]`);
    if (!comment) return;

    const replyForm = document.createElement('div');
    replyForm.className = 'reply-form mt-3';
    replyForm.innerHTML = `
        <form class="ajax-comment-form">
            <input type="hidden" name="parent_id" value="${commentId}">
            <div class="mb-3">
                <textarea name="content" class="form-control" rows="3" placeholder="写下你的回复..." required></textarea>
            </div>
            <div class="d-flex gap-2">
                <button type="submit" class="btn btn-primary btn-sm">
                    <i class="fas fa-reply me-1"></i>回复
                </button>
                <button type="button" class="btn btn-secondary btn-sm cancel-reply">取消</button>
            </div>
        </form>
    `;

    comment.appendChild(replyForm);

    // 取消回复
    replyForm.querySelector('.cancel-reply').addEventListener('click', function() {
        replyForm.remove();
    });

    // 提交回复
    replyForm.querySelector('form').addEventListener('submit', function(e) {
        e.preventDefault();
        submitComment(this);
    });

    // 聚焦到文本框
    replyForm.querySelector('textarea').focus();
}

// AJAX提交评论
function submitComment(form) {
    const formData = new FormData(form);
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn.innerHTML;
    
    // 显示加载状态
    submitBtn.innerHTML = '<span class="loading"></span> 提交中...';
    submitBtn.disabled = true;

    // 获取文章slug（从页面上的 data-post-slug 属性获取）
    const postSlug = document.querySelector('[data-post-slug]')?.dataset.postSlug;
    if (!postSlug) {
        // 降级：从 URL 路径解析
        const parts = window.location.pathname.split('/');
        // 查找 'post' 后的下一段
        const postIdx = parts.indexOf('post');
        postSlug = postIdx >= 0 ? parts[postIdx + 1] : null;
    }
    
    fetch(`/comment/add/${postSlug}/`, {
        method: 'POST',
        body: formData,
        headers: {
            'X-CSRFToken': document.querySelector('[name=csrfmiddlewaretoken]').value
        }
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            // 添加新评论到页面
            addCommentToPage(data.comment, formData.get('parent_id'));
            form.reset();
            
            // 如果是回复表单，移除它
            if (form.closest('.reply-form')) {
                form.closest('.reply-form').remove();
            }
            
            showNotification('评论提交成功！', 'success');
        } else {
            showNotification(data.error || '评论提交失败', 'error');
        }
    })
    .catch(error => {
        console.error('Error:', error);
        showNotification('网络错误，请稍后重试', 'error');
    })
    .finally(() => {
        submitBtn.innerHTML = originalText;
        submitBtn.disabled = false;
    });
}

// 添加评论到页面
function addCommentToPage(comment, parentId) {
    const commentHtml = `
        <div class="comment fade-in-up" data-comment-id="${comment.id}">
            <div class="comment-author">
                <i class="fas fa-user-circle me-2"></i>${comment.author}
            </div>
            <div class="comment-date">${comment.created_at}</div>
            <div class="comment-content">${comment.content}</div>
            <button class="btn btn-sm btn-outline-primary comment-reply-btn mt-2" data-comment-id="${comment.id}">
                <i class="fas fa-reply me-1"></i>回复
            </button>
        </div>
    `;

    if (parentId) {
        // 这是回复，添加到父评论下
        const parentComment = document.querySelector(`[data-comment-id="${parentId}"]`);
        if (parentComment) {
            let repliesContainer = parentComment.querySelector('.comment-replies');
            if (!repliesContainer) {
                repliesContainer = document.createElement('div');
                repliesContainer.className = 'comment-replies';
                parentComment.appendChild(repliesContainer);
            }
            repliesContainer.insertAdjacentHTML('beforeend', commentHtml);
        }
    } else {
        // 这是新评论，添加到评论列表顶部
        const commentsContainer = document.querySelector('.comments-list');
        if (commentsContainer) {
            commentsContainer.insertAdjacentHTML('afterbegin', commentHtml);
        }
    }

    // 重新绑定回复按钮事件
    initCommentSystem();
}

// 图片懒加载
function initImageLazyLoading() {
    const images = document.querySelectorAll('img[data-src]');
    
    if ('IntersectionObserver' in window) {
        const imageObserver = new IntersectionObserver((entries, observer) => {
            entries.forEach(entry => {
                if (entry.isIntersecting) {
                    const img = entry.target;
                    img.src = img.dataset.src;
                    img.classList.remove('lazy');
                    imageObserver.unobserve(img);
                }
            });
        });

        images.forEach(img => imageObserver.observe(img));
    } else {
        // 降级处理
        images.forEach(img => {
            img.src = img.dataset.src;
        });
    }
}

// 平滑滚动
function initSmoothScrolling() {
    const links = document.querySelectorAll('a[href^="#"]');
    links.forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const target = document.querySelector(this.getAttribute('href'));
            if (target) {
                target.scrollIntoView({
                    behavior: 'smooth',
                    block: 'start'
                });
            }
        });
    });
}


// 阅读进度条
function initReadingProgress() {
    const progressBar = document.createElement('div');
    progressBar.className = 'reading-progress';
    document.body.appendChild(progressBar);

    // 更新进度（使用防抖避免频繁触发）
    const updateProgress = function() {
        const winScroll = document.body.scrollTop || document.documentElement.scrollTop;
        const height = document.documentElement.scrollHeight - document.documentElement.clientHeight;
        const scrolled = (winScroll / height) * 100;
        progressBar.style.width = scrolled + '%';
    };
    window.addEventListener('scroll', debounce(updateProgress, 16));
}

// 通知系统
function showNotification(message, type = 'info') {
    const notification = document.createElement('div');
    notification.className = `notification notification-${type} animate__animated animate__bounceIn`;
    notification.innerHTML = `
        <i class="fas fa-${type === 'success' ? 'check-circle' : type === 'error' ? 'exclamation-circle' : 'info-circle'} me-2"></i>
        ${message}
        <button class="notification-close" aria-label="关闭">
            <i class="fas fa-times"></i>
        </button>
    `;

    document.body.appendChild(notification);

    // 移除动画类（关闭时不触发退出动画）
    notification.querySelector('.notification-close').addEventListener('click', function() {
        notification.classList.add('animate__fadeOut');
        setTimeout(() => notification.remove(), 300);
    });

    // 自动关闭改为淡出
    setTimeout(() => {
        if (notification.parentNode) {
            notification.classList.add('animate__fadeOut');
            setTimeout(() => notification.remove(), 300);
        }
    }, 5000);
}

// 工具函数
function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function throttle(func, limit) {
    let inThrottle;
    return function() {
        const args = arguments;
        const context = this;
        if (!inThrottle) {
            func.apply(context, args);
            inThrottle = true;
            setTimeout(() => inThrottle = false, limit);
        }
    };
}

// 页面初始加载动画
document.addEventListener('DOMContentLoaded', function() {
    // 主内容区域渐入
    const main = document.querySelector('.main-content');
    if (main) {
        main.style.opacity = '0';
        main.style.transition = 'opacity 0.5s ease';
        requestAnimationFrame(() => {
            main.style.opacity = '1';
        });
    }
});

