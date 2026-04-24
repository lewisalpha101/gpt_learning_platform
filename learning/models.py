from django.utils import timezone 
from django.db import models
from django.conf import settings
from django.contrib.auth.models import AbstractUser
class User(AbstractUser):
    """
    Custom User model for students. 
    Inheriting from AbstractUser is an IT security best practice.
    """
    is_student = models.BooleanField(default=True)
    
    def __str__(self):
        return self.username

class Lesson(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    content = models.TextField()
    level = models.CharField(max_length=20, choices=[('Entry', 'Entry'), ('Experienced', 'Experienced')])
    score = models.FloatField(default=0.0)
    is_passed = models.BooleanField(default=False) # The 70% Gate
    created_at = models.DateTimeField(auto_now_add=True)

# 3. THE QUESTION MODEL (Depends on Lesson)
class Question(models.Model):
    # This MUST be named 'section' to match your view
    section = models.ForeignKey('Section', related_name='questions', on_delete=models.CASCADE)
    text = models.TextField()
    option_a = models.CharField(max_length=255)
    option_b = models.CharField(max_length=255)
    option_c = models.CharField(max_length=255)
    option_d = models.CharField(max_length=255)
    # This MUST be named 'correct_option' to match your view
    correct_option = models.CharField(max_length=1) 

    def __cl__(self):
        return self.text

class Assessment(models.Model):
    lesson = models.ForeignKey(Lesson, on_delete=models.CASCADE, related_name='assessments')
    score = models.IntegerField(null=True, blank=True)
    total_questions = models.IntegerField(default=0)
    completed_at = models.DateTimeField(default=timezone.now)
class ChatMessage(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    message = models.TextField()
    response = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Chat with {self.user.username} on {self.created_at}"
class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.title}"
class UserProfile(models.Model):
    USER_ROLES = (
        ('student', 'Student'),
        ('teacher', 'Teacher'),
        ('parent', 'Parent'),
    )
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=USER_ROLES)
    
    # Only for parents: link to their child (the student)
    child = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='parents')

    def __str__(self):
        return f"{self.user.username} - {self.role}"

class Quiz(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

class Question(models.Model):
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.TextField()
    option_a = models.CharField(max_length=200)
    option_b = models.CharField(max_length=200)
    option_c = models.CharField(max_length=200)
    option_d = models.CharField(max_length=200)
    correct_answer = models.CharField(max_length=1, choices=[('A', 'A'), ('B', 'B'), ('C', 'C'), ('D', 'D')])

class Strand(models.Model):
    name = models.CharField(max_length=200)

class Section(models.Model):
    strand = models.ForeignKey(Strand, on_delete=models.CASCADE, related_name='sections')
    title = models.CharField(max_length=200)
    content = models.TextField() # Detailed notes go here
    order = models.PositiveIntegerField(default=0) # To keep them in sequence

    class Meta:
        ordering = ['order']

class UserProgress(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    # Stores the ID of the last completed section
    current_section = models.ForeignKey(Section, on_delete=models.SET_NULL, null=True)