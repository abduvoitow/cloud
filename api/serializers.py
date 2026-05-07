from rest_framework import serializers
from .models import Course, Student, Enrollment, Activity, Resource, Quiz, QuizAttempt


class EnrollmentSerializer(serializers.ModelSerializer):
    student_name = serializers.ReadOnlyField(source='student.name')

    class Meta:
        model = Enrollment
        fields = ['id', 'student', 'student_name', 'course', 'progress', 'enrolled_at']


class CourseSerializer(serializers.ModelSerializer):
    students_count = serializers.ReadOnlyField()  # property from model

    class Meta:
        model = Course
        fields = '__all__'


class StudentSerializer(serializers.ModelSerializer):
    # Which courses this student is enrolled in
    enrolled_courses = serializers.SerializerMethodField()
    user = serializers.SerializerMethodField()
    has_taken_any_test = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = ['id', 'name', 'result', 'status', 'user', 'enrolled_courses', 'has_taken_any_test']

    def get_has_taken_any_test(self, obj):
        return QuizAttempt.objects.filter(student=obj).exists()

    def get_user(self, obj):
        if obj.user:
            return {'id': obj.user.id, 'username': obj.user.username}
        return None

    def get_enrolled_courses(self, obj):
        # We want to see the quiz result for each course if available
        return [
            {
                'id': e.course.id, 
                'title': e.course.title, 
                'progress': e.progress,
                'icon': e.course.icon,
                'quiz_score': QuizAttempt.objects.filter(student=obj, quiz__course=e.course).order_by('completed_at').first().score if QuizAttempt.objects.filter(student=obj, quiz__course=e.course).exists() else None,
                'quiz_total': QuizAttempt.objects.filter(student=obj, quiz__course=e.course).order_by('completed_at').first().total_questions if QuizAttempt.objects.filter(student=obj, quiz__course=e.course).exists() else None,
                'resources': ResourceSerializer(e.course.resources.all(), many=True).data
            }
            for e in obj.enrollments.select_related('course').all()
        ]


class ActivitySerializer(serializers.ModelSerializer):
    class Meta:
        model = Activity
        fields = '__all__'


class ResourceSerializer(serializers.ModelSerializer):
    course_title = serializers.ReadOnlyField(source='course.title')
    file_size = serializers.SerializerMethodField()

    class Meta:
        model = Resource
        fields = ['id', 'title', 'resource_type', 'course', 'course_title', 'file', 'link', 'created_at', 'file_size']

    def get_file_size(self, obj):
        if obj.file:
            try:
                size = obj.file.size
                if size < 1024:
                    return f"{size} B"
                elif size < 1024 * 1024:
                    return f"{round(size / 1024, 1)} KB"
                else:
                    return f"{round(size / (1024 * 1024), 1)} MB"
            except:
                return None
        return None


class QuizSerializer(serializers.ModelSerializer):
    course_title = serializers.ReadOnlyField(source='course.title')

    class Meta:
        model = Quiz
        fields = ['id', 'title', 'course', 'course_title', 'questions', 'created_at']


class QuizAttemptSerializer(serializers.ModelSerializer):
    student_name = serializers.ReadOnlyField(source='student.name')
    quiz_title   = serializers.ReadOnlyField(source='quiz.title')
    course_title = serializers.ReadOnlyField(source='quiz.course.title')
    completed_at = serializers.DateTimeField(format="%Y-%m-%d %H:%M:%S", read_only=True)
    # student frontend tomonidan yuborilmaydi, perform_create da o'rnatiladi
    student = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = QuizAttempt
        fields = '__all__'
