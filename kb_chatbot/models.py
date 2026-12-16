import uuid

from django.db import models
from pgvector.django import VectorField
from companies.models import Companies




class Documents(models.Model):
    company_id = models.ForeignKey(Companies, on_delete=models.CASCADE, null=False)
    file_name = models.CharField(max_length=255, null = False)
    file_type = models.CharField(max_length=255, null = False)
    source_url = models.TextField(null=True, blank=True)
    file = models.FileField(upload_to="documents/", null=True, blank=True)
    status = models.CharField(max_length=20,choices=[("processing", "Processing"),("completed", "Completed"),("failed", "Failed"),],default="processing",)
    uploaded_at = models.DateTimeField(auto_now_add=True)

class Conversation(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    company_id = models.ForeignKey(Companies, on_delete=models.CASCADE)
    last_active_at = models.DateTimeField(auto_now=True)
    status = models.CharField(max_length=20, default="active")





class Chunks(models.Model):
    company_id = models.ForeignKey(Companies, on_delete=models.CASCADE, null=False)
    Document_id = models.ForeignKey(Documents, on_delete=models.CASCADE, null=False)
    text = models.TextField()
    embedding = VectorField(dimensions=768, null=True, blank=True)
    created_at = models.DateTimeField(auto_now= True)



