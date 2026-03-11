from django.test import TestCase
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework import status
from news.models import Category, Article, Comment

User = get_user_model()


class BaseTestCase(TestCase):
    """Base class with common user/data setup."""

    def setUp(self):
        self.client = APIClient()

        # Create users
        self.admin = User.objects.create_superuser(
            username='admin', password='Admin@1234', email='admin@test.com',
            role=User.Role.ADMIN,
        )
        self.journalist = User.objects.create_user(
            username='journalist', password='Journ@1234', email='j@test.com',
            role=User.Role.JOURNALIST,
        )
        self.reader = User.objects.create_user(
            username='reader', password='Reader@1234', email='r@test.com',
            role=User.Role.READER,
        )
        self.journalist2 = User.objects.create_user(
            username='journalist2', password='Journ2@1234', email='j2@test.com',
            role=User.Role.JOURNALIST,
        )

        # Create category
        self.category = Category.objects.create(name='Technology')

        # Create articles
        self.published_article = Article.objects.create(
            title='Published Article',
            content='Content of published article.',
            author=self.journalist,
            category=self.category,
            status=Article.Status.PUBLISHED,
        )
        self.draft_article = Article.objects.create(
            title='Draft Article',
            content='Content of draft article.',
            author=self.journalist,
            category=self.category,
            status=Article.Status.DRAFT,
        )

        # Create comment
        self.comment = Comment.objects.create(
            article=self.published_article,
            user=self.reader,
            content='Great article!',
        )

    def auth_as(self, user):
        self.client.force_authenticate(user=user)

    def unauth(self):
        self.client.force_authenticate(user=None)


# ======================= MODEL TESTS =======================

class UserModelTest(TestCase):
    def test_create_user_with_role(self):
        user = User.objects.create_user(
            username='testuser', password='pass1234', role=User.Role.READER,
        )
        self.assertEqual(user.role, User.Role.READER)
        self.assertFalse(user.is_journalist)
        self.assertFalse(user.is_admin_user)

    def test_journalist_property(self):
        user = User.objects.create_user(
            username='juser', password='pass1234', role=User.Role.JOURNALIST,
        )
        self.assertTrue(user.is_journalist)

    def test_admin_property(self):
        user = User.objects.create_superuser(
            username='auser', password='pass1234', role=User.Role.ADMIN,
        )
        self.assertTrue(user.is_admin_user)


class CategoryModelTest(TestCase):
    def test_auto_slug(self):
        cat = Category.objects.create(name='World News')
        self.assertEqual(cat.slug, 'world-news')


class ArticleModelTest(TestCase):
    def test_auto_slug(self):
        user = User.objects.create_user(
            username='au', password='pass1234', role=User.Role.JOURNALIST,
        )
        article = Article.objects.create(
            title='Hello World', content='Body', author=user,
        )
        self.assertEqual(article.slug, 'hello-world')

    def test_unique_slug(self):
        user = User.objects.create_user(
            username='au2', password='pass1234', role=User.Role.JOURNALIST,
        )
        a1 = Article.objects.create(title='Same Title', content='Body', author=user)
        a2 = Article.objects.create(title='Same Title', content='Body2', author=user)
        self.assertNotEqual(a1.slug, a2.slug)


# ===================== AUTH ENDPOINT TESTS =====================

class AuthEndpointTest(BaseTestCase):

    def test_register_reader(self):
        data = {
            'username': 'newreader',
            'email': 'new@test.com',
            'password': 'StrongP@ss1',
            'password2': 'StrongP@ss1',
            'role': 'reader',
        }
        res = self.client.post('/api/auth/register/', data)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.get(username='newreader').role, User.Role.READER)

    def test_register_journalist(self):
        data = {
            'username': 'newjourn',
            'email': 'nj@test.com',
            'password': 'StrongP@ss1',
            'password2': 'StrongP@ss1',
            'role': 'journalist',
        }
        res = self.client.post('/api/auth/register/', data)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.get(username='newjourn').role, User.Role.JOURNALIST)

    def test_register_password_mismatch(self):
        data = {
            'username': 'misuser',
            'email': 'mis@test.com',
            'password': 'StrongP@ss1',
            'password2': 'DifferentP@ss',
            'role': 'reader',
        }
        res = self.client.post('/api/auth/register/', data)
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_returns_tokens(self):
        data = {'username': 'reader', 'password': 'Reader@1234'}
        res = self.client.post('/api/auth/login/', data)
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data)
        self.assertIn('refresh', res.data)

    def test_refresh_token(self):
        login = self.client.post('/api/auth/login/',
                                 {'username': 'reader', 'password': 'Reader@1234'})
        refresh = login.data['refresh']
        res = self.client.post('/api/auth/refresh/', {'refresh': refresh})
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data)


# ===================== USER ENDPOINT TESTS =====================

class UserEndpointTest(BaseTestCase):

    def test_me_authenticated(self):
        self.auth_as(self.reader)
        res = self.client.get('/api/users/me/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['username'], 'reader')

    def test_me_unauthenticated(self):
        res = self.client.get('/api/users/me/')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_list_admin_only(self):
        self.auth_as(self.admin)
        res = self.client.get('/api/users/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_user_list_forbidden_for_reader(self):
        self.auth_as(self.reader)
        res = self.client.get('/api/users/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_user_list_forbidden_for_journalist(self):
        self.auth_as(self.journalist)
        res = self.client.get('/api/users/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


# ==================== ARTICLE ENDPOINT TESTS ====================

class ArticleEndpointTest(BaseTestCase):

    def test_list_published_unauthenticated(self):
        """Unauthenticated users only see published articles."""
        res = self.client.get('/api/news/articles/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        titles = [a['title'] for a in res.data['results']]
        self.assertIn('Published Article', titles)
        self.assertNotIn('Draft Article', titles)

    def test_reader_cannot_create_article(self):
        """Readers should NOT be allowed to create articles."""
        self.auth_as(self.reader)
        data = {'title': 'Hacked', 'content': 'Bad', 'status': 'published'}
        res = self.client.post('/api/news/articles/', data)
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_journalist_can_create_article(self):
        """Journalists CAN create articles."""
        self.auth_as(self.journalist)
        data = {
            'title': 'New Article',
            'content': 'Body of new article',
            'category': self.category.pk,
            'status': 'draft',
        }
        res = self.client.post('/api/news/articles/', data)
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Article.objects.get(pk=res.data['id']).author, self.journalist)

    def test_journalist_can_update_own_article(self):
        self.auth_as(self.journalist)
        res = self.client.patch(
            f'/api/news/articles/{self.draft_article.pk}/',
            {'title': 'Updated Title'},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_journalist_cannot_update_others_article(self):
        self.auth_as(self.journalist2)
        res = self.client.patch(
            f'/api/news/articles/{self.draft_article.pk}/',
            {'title': 'Hijack'},
        )
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_update_any_article(self):
        self.auth_as(self.admin)
        res = self.client.patch(
            f'/api/news/articles/{self.draft_article.pk}/',
            {'title': 'Admin Updated'},
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_article_detail(self):
        res = self.client.get(f'/api/news/articles/{self.published_article.pk}/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['title'], 'Published Article')

    def test_journalist_sees_own_drafts(self):
        self.auth_as(self.journalist)
        res = self.client.get('/api/news/articles/')
        titles = [a['title'] for a in res.data['results']]
        self.assertIn('Draft Article', titles)

    def test_reader_does_not_see_drafts(self):
        self.auth_as(self.reader)
        res = self.client.get('/api/news/articles/')
        titles = [a['title'] for a in res.data['results']]
        self.assertNotIn('Draft Article', titles)


# ==================== COMMENT ENDPOINT TESTS ====================

class CommentEndpointTest(BaseTestCase):

    def test_list_comments(self):
        res = self.client.get(
            f'/api/news/articles/{self.published_article.pk}/comments/'
        )
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_add_comment_authenticated(self):
        self.auth_as(self.reader)
        data = {'content': 'Nice one!'}
        res = self.client.post(
            f'/api/news/articles/{self.published_article.pk}/comments/',
            data,
        )
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_add_comment_unauthenticated(self):
        data = {'content': 'Spam'}
        res = self.client.post(
            f'/api/news/articles/{self.published_article.pk}/comments/',
            data,
        )
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_delete_own_comment(self):
        self.auth_as(self.reader)
        res = self.client.delete(f'/api/news/comments/{self.comment.pk}/')
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_comment_by_admin(self):
        self.auth_as(self.admin)
        res = self.client.delete(f'/api/news/comments/{self.comment.pk}/')
        self.assertEqual(res.status_code, status.HTTP_204_NO_CONTENT)

    def test_delete_comment_forbidden_for_other_user(self):
        self.auth_as(self.journalist)
        res = self.client.delete(f'/api/news/comments/{self.comment.pk}/')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)


# ==================== CATEGORY ENDPOINT TESTS ====================

class CategoryEndpointTest(BaseTestCase):

    def test_list_categories(self):
        res = self.client.get('/api/news/categories/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)

    def test_create_category_admin(self):
        self.auth_as(self.admin)
        res = self.client.post('/api/news/categories/', {'name': 'Sports'})
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)

    def test_create_category_forbidden_for_reader(self):
        self.auth_as(self.reader)
        res = self.client.post('/api/news/categories/', {'name': 'Hack'})
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)
