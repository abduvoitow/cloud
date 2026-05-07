from django.db import models
from django.contrib.auth.models import User


class Course(models.Model):
    LEVEL_CHOICES = [
        ("Boshlang'ich", "Boshlang'ich"),
        ("O'rta", "O'rta"),
        ("Oliy", "Oliy"),
    ]
    title          = models.CharField(max_length=255)
    category       = models.CharField(max_length=100)
    level          = models.CharField(max_length=50, choices=LEVEL_CHOICES, default="O'rta")
    description    = models.TextField(blank=True)
    modules        = models.IntegerField(default=10)
    hours          = models.IntegerField(default=20)
    progress       = models.IntegerField(default=0)
    created_at     = models.DateTimeField(auto_now_add=True)
    icon           = models.CharField(max_length=10, default='📚')
    color_gradient = models.CharField(max_length=255, default='linear-gradient(135deg,#1a1f3c,#0f3460)')

    def __str__(self):
        return self.title

    @property
    def students_count(self):
        return self.enrollments.count()


class Student(models.Model):
    user   = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile', null=True, blank=True)
    name   = models.CharField(max_length=255)
    result = models.IntegerField(default=0)
    status = models.CharField(max_length=50, default='Faol')

    def __str__(self):
        return self.name


class Enrollment(models.Model):
    """Bitta o'quvchi ko'plab kurslarda o'qiy oladi."""
    student    = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='enrollments')
    course     = models.ForeignKey(Course,  on_delete=models.CASCADE, related_name='enrollments')
    enrolled_at = models.DateTimeField(auto_now_add=True)
    progress   = models.IntegerField(default=0)

    class Meta:
        unique_together = ['student', 'course']

    def __str__(self):
        return f"{self.student.name} → {self.course.title}"


class Activity(models.Model):
    title     = models.CharField(max_length=255)
    type      = models.CharField(max_length=50)
    timestamp = models.DateTimeField(auto_now_add=True)
    icon      = models.CharField(max_length=10, default='📊')
    color     = models.CharField(max_length=20, default='blue')

    class Meta:
        verbose_name_plural = 'Activities'


class Resource(models.Model):
    TYPE_CHOICES = [
        ('PDF', 'PDF hujjat'),
        ('PPTX', 'Prezentatsiya (PPTX)'),
        ('DOCX', 'Hujjat (DOCX)'),
        ('Video', 'Video dars (MP4)'),
        ('File', 'Boshqa fayl'),
    ]
    title = models.CharField(max_length=255)
    resource_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='PDF')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='resources')
    file = models.FileField(upload_to='', null=True, blank=True)
    link = models.URLField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.course.title})"


class Quiz(models.Model):
    title = models.CharField(max_length=255)
    course = models.ForeignKey(Course, on_delete=models.CASCADE, related_name='quizzes')
    questions = models.JSONField(default=list)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.title} ({self.course.title})"


class QuizAttempt(models.Model):
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name='quiz_attempts')
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='attempts')
    score = models.IntegerField()
    total_questions = models.IntegerField()
    completed_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.student.name} - {self.quiz.title}: {self.score}/{self.total_questions}"
