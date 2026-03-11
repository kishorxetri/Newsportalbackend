from rest_framework import generics, permissions, status
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from rest_framework.filters import SearchFilter, OrderingFilter

from .models import Category, Article, Comment
from .serializers import (
    CategorySerializer,
    ArticleListSerializer,
    ArticleDetailSerializer,
    ArticleCreateUpdateSerializer,
    CommentSerializer,
)
from .permissions import IsJournalistOrReadOnly, IsOwnerOrReadOnly, IsAdminUser


# ──────────────────────────── Category ────────────────────────────
class CategoryListView(generics.ListCreateAPIView):
    """
    GET  /api/news/categories/  — List all categories.
    POST /api/news/categories/  — Create category (Admin only).
    """
    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_permissions(self):
        if self.request.method == 'POST':
            return [IsAdminUser()]
        return [permissions.AllowAny()]


# ──────────────────────────── Article ─────────────────────────────
class ArticleListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/news/articles/     — List published articles (filterable).
    POST /api/news/articles/     — Create article (Journalist/Admin).
    """
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['category', 'status', 'author']
    search_fields = ['title', 'content']
    ordering_fields = ['created_at', 'title']
    permission_classes = [IsJournalistOrReadOnly]

    def get_queryset(self):
        qs = Article.objects.select_related('author', 'category')
        # Non-authenticated or readers only see published articles
        if not self.request.user.is_authenticated:
            return qs.filter(status=Article.Status.PUBLISHED)
        if self.request.user.is_admin_user:
            return qs  # admins see everything
        if self.request.user.is_journalist:
            # journalists see published + their own drafts
            from django.db.models import Q
            return qs.filter(
                Q(status=Article.Status.PUBLISHED) | Q(author=self.request.user)
            )
        return qs.filter(status=Article.Status.PUBLISHED)

    def get_serializer_class(self):
        if self.request.method == 'POST':
            return ArticleCreateUpdateSerializer
        return ArticleListSerializer

    def perform_create(self, serializer):
        serializer.save(author=self.request.user)


class ArticleDetailView(generics.RetrieveUpdateDestroyAPIView):
    """
    GET/PUT/PATCH/DELETE /api/news/articles/{id}/
    """
    queryset = Article.objects.select_related('author', 'category').prefetch_related('comments')
    permission_classes = [IsJournalistOrReadOnly, IsOwnerOrReadOnly]

    def get_serializer_class(self):
        if self.request.method in ('PUT', 'PATCH'):
            return ArticleCreateUpdateSerializer
        return ArticleDetailSerializer


# ──────────────────────────── Comment ─────────────────────────────
class CommentListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/news/articles/{article_id}/comments/ — List comments.
    POST /api/news/articles/{article_id}/comments/ — Add comment (auth).
    """
    serializer_class = CommentSerializer

    def get_queryset(self):
        return Comment.objects.filter(
            article_id=self.kwargs['article_id']
        ).select_related('user')

    def get_permissions(self):
        if self.request.method == 'POST':
            return [permissions.IsAuthenticated()]
        return [permissions.AllowAny()]

    def perform_create(self, serializer):
        serializer.save(
            user=self.request.user,
            article_id=self.kwargs['article_id'],
        )


class CommentDeleteView(generics.DestroyAPIView):
    """
    DELETE /api/news/comments/{id}/ — Delete comment (author or Admin).
    """
    queryset = Comment.objects.all()
    serializer_class = CommentSerializer
    permission_classes = [permissions.IsAuthenticated, IsOwnerOrReadOnly]
