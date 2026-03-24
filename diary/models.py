from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

class UserProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    is_premium = models.BooleanField(default=False)
    premium_expiry = models.DateTimeField(null=True, blank=True)
    premium_templates = models.ManyToManyField('Template', blank=True)
    premium_fonts = models.ManyToManyField('Font', blank=True)
    
    # OTP fields for password reset
    otp = models.CharField(max_length=6, null=True, blank=True)
    otp_created_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.user.username}'s Profile"

class DiaryEntry(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_public = models.BooleanField(default=False)
    template = models.CharField(max_length=100, default='default')
    font = models.CharField(max_length=100, default='default')

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['-created_at']

class Template(models.Model):
    name = models.CharField(max_length=100)
    description = models.TextField()
    css_file = models.FileField(upload_to='templates/')
    is_premium = models.BooleanField(default=False)
    price = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return self.name

class Font(models.Model):
    name = models.CharField(max_length=100)
    font_file = models.FileField(upload_to='fonts/')
    is_premium = models.BooleanField(default=False)
    price = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)

    def __str__(self):
        return self.name

class AccessRequest(models.Model):
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='access_requests')
    diary_entry = models.ForeignKey(DiaryEntry, on_delete=models.CASCADE)
    message = models.TextField(blank=True)
    requested_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    ], default='pending')

    def __str__(self):
        return f"{self.requester.username} requesting access to {self.diary_entry.title}"

    def approve(self):
        self.status = 'approved'
        self.save()

    def reject(self):
        self.status = 'rejected'
        self.save()

    class Meta:
        ordering = ['-requested_at']

class SharedEntry(models.Model):
    diary_entry = models.ForeignKey(DiaryEntry, on_delete=models.CASCADE)
    shared_with = models.ForeignKey(User, on_delete=models.CASCADE)
    shared_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField(null=True, blank=True)

    def __str__(self):
        return f"{self.diary_entry.title} shared with {self.shared_with.username}"

    class Meta:
        unique_together = ['diary_entry', 'shared_with']

class Reminder(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reminders')
    title = models.CharField(max_length=200)
    note = models.TextField(blank=True)
    due_date = models.DateTimeField(null=True, blank=True)
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    is_done = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ['is_done', 'due_date', '-created_at']
