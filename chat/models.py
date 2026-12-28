"""Database models. Chat history lives here, so it survives logout."""
from django.conf import settings
from django.db import models


class Document(models.Model):
    """A PDF uploaded by one user."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    name = models.CharField(max_length=200)
    created = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return str(self.name)


class Message(models.Model):
    """One question and its answer."""

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="messages")
    question = models.TextField()
    search_query = models.TextField()
    answer = models.TextField()
    sources = models.JSONField(default=list)
    settings_used = models.CharField(max_length=100)
    scores = models.JSONField(default=dict)
    feedback = models.SmallIntegerField(default=0)
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        """Oldest first."""

        ordering = ["created"]

    def __str__(self):
        return str(self.question)[:50]
