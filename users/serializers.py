from rest_framework import serializers
from .models import User
from posts.serializers import PostSerializer

class UserCompareSerializer(serializers.ModelSerializer):
    posts = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'posts']

    def get_posts(self, obj):
        posts = getattr(obj, 'posts_cache', obj.posts.all())
        return PostSerializer(posts, many=True).data
