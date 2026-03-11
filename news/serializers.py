from rest_framework import serializers
from django.contrib.auth import get_user_model
from .models import Category, Article, Comment

User = get_user_model()


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'slug')
        read_only_fields = ('slug',)


class ArticleListSerializer(serializers.ModelSerializer):
    """Compact serializer for article listings."""
    author = serializers.StringRelatedField()
    category = CategorySerializer(read_only=True)
    comment_count = serializers.IntegerField(source='comments.count', read_only=True)

    class Meta:
        model = Article
        fields = ('id', 'title', 'slug', 'author', 'category', 'status',
                  'comment_count', 'created_at', 'updated_at')


class CommentSerializer(serializers.ModelSerializer):
    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Comment
        fields = ('id', 'article', 'user', 'content', 'created_at')
        read_only_fields = ('id', 'article', 'user', 'created_at')


class ArticleDetailSerializer(serializers.ModelSerializer):
    """Full article detail with nested comments."""
    author = serializers.StringRelatedField(read_only=True)
    category = CategorySerializer(read_only=True)
    comments = CommentSerializer(many=True, read_only=True)

    class Meta:
        model = Article
        fields = ('id', 'title', 'slug', 'content', 'author', 'category',
                  'status', 'comments', 'created_at', 'updated_at')


class ArticleCreateUpdateSerializer(serializers.ModelSerializer):
    """Serializer for creating / updating articles."""

    class Meta:
        model = Article
        fields = ('id', 'title', 'content', 'category', 'status',
                  'slug', 'created_at', 'updated_at')
        read_only_fields = ('id', 'slug', 'created_at', 'updated_at')
