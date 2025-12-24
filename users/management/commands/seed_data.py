from django.core.management.base import BaseCommand
from faker import Faker
import random

from users.models import User
from posts.models import Post
from comments.models import Comment

fake = Faker()


class Command(BaseCommand):
    help = "Seed database with dummy users, posts, and comments"

    def add_arguments(self, parser):
        parser.add_argument("--users", type=int, default=10)
        parser.add_argument("--posts", type=int, default=3)
        parser.add_argument("--comments", type=int, default=5)

    def handle(self, *args, **options):
        users_count = options["users"]
        posts_per_user = options["posts"]
        comments_per_post = options["comments"]

        users = []

        self.stdout.write(f"Creating {users_count} users...")
        for _ in range(users_count):
            user = User.objects.create_user(
                username=fake.unique.user_name(),
                password="password123"
            )
            users.append(user)

        self.stdout.write("Creating posts and comments...")
        for user in users:
            for _ in range(posts_per_user):
                post = Post.objects.create(
                    author=user,
                    title=fake.sentence(),
                    content=fake.text()
                )

                for _ in range(comments_per_post):
                    Comment.objects.create(
                        post=post,
                        author=random.choice(users),
                        content=fake.sentence()
                    )

        self.stdout.write(
            self.style.SUCCESS(
                f"✅ Created {users_count} users, "
                f"{users_count * posts_per_user} posts, "
                f"{users_count * posts_per_user * comments_per_post} comments"
            )
        )
