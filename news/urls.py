from django.urls import path
from .views import (
    CategoryListView,
    ArticleListCreateView,
    ArticleDetailView,
    CommentListCreateView,
    CommentDeleteView,
)

urlpatterns = [
    # Categories
    path('categories/', CategoryListView.as_view(), name='category-list'),

    # Articles
    path('articles/', ArticleListCreateView.as_view(), name='article-list'),
    path('articles/<int:pk>/', ArticleDetailView.as_view(), name='article-detail'),

    # Comments (nested under articles)
    path('articles/<int:article_id>/comments/',
         CommentListCreateView.as_view(), name='comment-list'),

    # Comment delete (top-level by comment id)
    path('comments/<int:pk>/',
         CommentDeleteView.as_view(), name='comment-delete'),
]
