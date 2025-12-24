from django.db.models import Count
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

from .models import User
from .serializers import UserCompareSerializer
from posts.models import Post
from comments.models import Comment


class CompareUserView(APIView):
    def get(self, request, user_id):
        mode = (request.query_params.get("mode") or "naive").lower()
        if mode not in {"naive", "optimized", "advanced"}:
            return Response(
                {"detail": "Invalid mode. Use naive | optimized | advanced."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            user = User.objects.get(id=user_id)
        except User.DoesNotExist:
            return Response(
                {"detail": "User not found"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # 1) Naive (INTENTIONALLY WRONG) — demonstrates N+1
        if mode == "naive":
            posts = list(user.posts.all())  # query: posts by user
            for p in posts:
                # N+1: per-post query for comments
                p.comments_count = Comment.objects.filter(post=p).count()
            user.posts_cache = posts

        # 2) Optimized — fix N+1 by prefetching
        elif mode == "optimized":
            user = (
                User.objects
                .prefetch_related("posts", "posts__comments")
                .get(id=user_id)
            )
            posts = list(user.posts.all())  # uses prefetched posts
            for p in posts:
                # Use prefetched comments; no extra queries
                p.comments_count = len(p.comments.all())
            user.posts_cache = posts

        # 3) Advanced — let DB compute counts (annotate)
        else:  # mode == "advanced"
            posts = (
                Post.objects
                .filter(author=user)
                .annotate(comments_count=Count("comments"))
            )
            user.posts_cache = posts

        serializer = UserCompareSerializer(user)
        return Response(serializer.data)
