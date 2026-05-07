import requests
import json
import re
import google.generativeai as genai
from django.conf import settings
from rest_framework import viewsets, status, views
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.contrib.auth.models import User
from .models import Course, Student, Enrollment, Activity, Resource, Quiz, QuizAttempt
from .serializers import (
    CourseSerializer, StudentSerializer, EnrollmentSerializer, 
    ActivitySerializer, ResourceSerializer, QuizSerializer, QuizAttemptSerializer
)

class QuizAttemptViewSet(viewsets.ModelViewSet):
    queryset = QuizAttempt.objects.all()
    serializer_class = QuizAttemptSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return QuizAttempt.objects.all()
        return QuizAttempt.objects.filter(student__user=user)

    def perform_create(self, serializer):
        student = Student.objects.get(user=self.request.user)
        quiz = serializer.validated_data['quiz']
        
        # 1. Tekshiramiz: bu talaba ushbu testni oldin topshirganmi?
        if QuizAttempt.objects.filter(student=student, quiz=quiz).exists():
            from rest_framework.exceptions import ValidationError
            raise ValidationError("Siz ushbu testni allaqachon topshirgansiz. Faqat birinchi natija saqlanadi.")
            
        # 2. Urinishni saqlaymiz (bu birinchi va yagona urinish bo'ladi)
        attempt = serializer.save(student=student)
        
        # 3. Kurs bo'yicha progressni yangilash (Enrollment)
        # Ushbu test qaysi kursga tegishli bo'lsa, o'sha kursdagi progressni yangilaymiz
        try:
            enrollment = Enrollment.objects.get(student=student, course=quiz.course)
            # Progressni hisoblash: (to'g'ri javoblar / jami savollar) * 100
            current_quiz_percent = int((attempt.score / attempt.total_questions) * 100)
            
            # Agar kursda bir nechta test bo'lsa, o'rtachasini olish mumkin. 
            # Hozircha ushbu test natijasini kurs progressiga to'g'ridan-to'g'ri yozamiz.
            enrollment.progress = current_quiz_percent
            enrollment.save()
        except Enrollment.DoesNotExist:
            pass

        # 4. Talabaning umumiy (global) natijasini yangilash
        # Barcha kurslardagi progresslarning o'rtachasini olamiz
        all_enrollments = student.enrollments.all()
        if all_enrollments.exists():
            total_progress = sum(e.progress for e in all_enrollments)
            student.result = int(total_progress / all_enrollments.count())
            student.save()

class CourseViewSet(viewsets.ModelViewSet):
    queryset = Course.objects.all()
    serializer_class = CourseSerializer

    @action(detail=True, methods=['get'], url_path='students')
    def enrolled_students(self, request, pk=None):
        course = self.get_object()
        enrollments = course.enrollments.select_related('student__user')
        data = [
            {
                'enrollment_id': e.id,
                'student_id': e.student.id,
                'name': e.student.name,
                'username': e.student.user.username if e.student.user else None,
                'result': e.student.result,
                'progress': e.progress,
                'has_taken_test': QuizAttempt.objects.filter(student=e.student, quiz__course=course).exists(),
                'status': e.student.status
            }
            for e in enrollments
        ]
        return Response(data)

    @action(detail=True, methods=['post'], url_path='enroll')
    def enroll(self, request, pk=None):
        course = self.get_object()
        student_id = request.data.get('student_id')
        if not student_id:
            return Response({'error': 'student_id kerak'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            student = Student.objects.get(id=student_id)
        except Student.DoesNotExist:
            return Response({'error': 'Talaba topilmadi'}, status=status.HTTP_404_NOT_FOUND)
        enrollment, created = Enrollment.objects.get_or_create(student=student, course=course)
        if not created:
            return Response({'error': 'Bu talaba allaqachon ushbu kursga biriktirilgan'}, status=status.HTTP_400_BAD_REQUEST)
        return Response({'message': f'{student.name} muvaffaqiyatli biriktirildi!'}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['delete'], url_path='unenroll/(?P<student_id>[^/.]+)')
    def unenroll(self, request, pk=None, student_id=None):
        course = self.get_object()
        Enrollment.objects.filter(student_id=student_id, course=course).delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all()
    serializer_class = StudentSerializer

    def create(self, request, *args, **kwargs):
        data = request.data
        username = data.get('username')
        password = data.get('password')
        name     = data.get('name')

        if not username or not password or not name:
            return Response({'error': 'Ism, username va parol kerak'}, status=status.HTTP_400_BAD_REQUEST)
        if User.objects.filter(username=username).exists():
            return Response({'error': 'Bu username allaqachon mavjud'}, status=status.HTTP_400_BAD_REQUEST)

        user    = User.objects.create_user(username=username, password=password, first_name=name)
        student = Student.objects.create(user=user, name=name, result=data.get('result', 0), status='Faol')
        
        course_id = data.get('course')
        if course_id:
            try:
                course = Course.objects.get(id=course_id)
                Enrollment.objects.create(student=student, course=course, progress=student.result)
            except Course.DoesNotExist:
                pass

        serializer = self.get_serializer(student)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    def update(self, request, *args, **kwargs):
        student = self.get_object()
        data = request.data
        user = student.user
        if 'username' in data:
            if User.objects.filter(username=data['username']).exclude(id=user.id).exists():
                return Response({'error': 'Bu username allaqachon mavjud'}, status=status.HTTP_400_BAD_REQUEST)
            user.username = data['username']
        if 'password' in data and data['password']:
            user.set_password(data['password'])
        if 'name' in data:
            user.first_name = data['name']
        user.save()

        if 'name' in data:
            student.name = data['name']
        if 'result' in data:
            student.result = data['result']
        if 'status' in data:
            student.status = data['status']
        student.save()

        course_id = data.get('course')
        if course_id:
            try:
                course = Course.objects.get(id=course_id)
                Enrollment.objects.get_or_create(student=student, course=course, defaults={'progress': student.result})
            except Course.DoesNotExist:
                pass

        serializer = self.get_serializer(student)
        return Response(serializer.data)

    @action(detail=False, methods=['post'], url_path='import')
    def import_excel(self, request):
        if 'file' not in request.FILES:
            return Response({'error': 'Fayl yuklanmadi'}, status=status.HTTP_400_BAD_REQUEST)
        excel_file = request.FILES['file']
        try:
            import openpyxl
            wb = openpyxl.load_workbook(excel_file)
            sheet = wb.active
            created_count = 0
            skipped_count = 0
            for i, row in enumerate(sheet.iter_rows(min_row=2, values_only=True)):
                if not row or not row[0]: continue
                name = str(row[0]).strip()
                username = str(row[1]).strip() if len(row) > 1 and row[1] else None
                password = str(row[2]).strip() if len(row) > 2 and row[2] else '123456'
                if not username or User.objects.filter(username=username).exists():
                    skipped_count += 1
                    continue
                user = User.objects.create_user(username=username, password=password, first_name=name)
                Student.objects.create(user=user, name=name, result=0, status='Faol')
                created_count += 1
            return Response({'message': f'Import yakunlandi: {created_count} ta qo\'shildi, {skipped_count} ta o\'tkazib yuborildi.'})
        except Exception as e:
            return Response({'error': str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

    @action(detail=False, methods=['get'], url_path='export')
    def export_excel(self, request):
        import openpyxl
        from django.http import HttpResponse
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Talabalar"
        ws.append(["Ism Familiya", "Login", "Kurslari"])
        for student in self.get_queryset():
            courses_list = [e.course.title for e in student.enrollments.all()]
            ws.append([student.name, student.user.username, ", ".join(courses_list)])
        response = HttpResponse(content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        response['Content-Disposition'] = 'attachment; filename="talabalar.xlsx"'
        wb.save(response)
        return response

class ActivityViewSet(viewsets.ModelViewSet):
    queryset = Activity.objects.all().order_by('-timestamp')
    serializer_class = ActivitySerializer

class ResourceViewSet(viewsets.ModelViewSet):
    queryset = Resource.objects.all().order_by('-created_at')
    serializer_class = ResourceSerializer

class QuizViewSet(viewsets.ModelViewSet):
    queryset = Quiz.objects.all().order_by('-created_at')
    serializer_class = QuizSerializer

class MeView(views.APIView):
    permission_classes = [IsAuthenticated]
    def get(self, request):
        user    = request.user
        role    = 'admin' if user.is_staff else 'student'
        student_data = None
        if hasattr(user, 'student_profile'):
            student_data = StudentSerializer(user.student_profile).data
        return Response({
            'username': user.username,
            'name': user.first_name or user.username,
            'role': role,
            'student_profile': student_data
        })

class AIGenerateQuizView(views.APIView):
    permission_classes = [IsAuthenticated]
    def post(self, request):
        topic = request.data.get('topic')
        if not topic:
            return Response({'error': 'Mavzu kiritilishi shart'}, status=400)
        try:
            genai.configure(api_key=settings.GEMINI_API_KEY)
            model = genai.GenerativeModel('gemini-flash-latest')
            prompt = f"""Generate a professional educational test in Uzbek language on the topic: "{topic}". 
            Requirements:
            - Return exactly 10 questions.
            - Each question must have exactly 4 multiple choice options.
            - The output must be a valid JSON array of objects.
            - Each object must have these keys: "q" (the question text), "opts" (array of 4 strings), "correct" (0-based index of correct option), "explanation" (short explanation why it is correct).
            - Language: Uzbek.
            - Provide ONLY the JSON array, no other text."""
            response = model.generate_content(prompt)
            ai_text = response.text
            cleaned_json = re.sub(r'```json|```', '', ai_text).strip()
            json_match = re.search(r'\[.*\]', cleaned_json, re.DOTALL)
            if json_match:
                cleaned_json = json_match.group(0)
            questions = json.loads(cleaned_json)
            return Response(questions)
        except Exception as e:
            print(f"Gemini Primary Error: {str(e)}")
            try:
                model = genai.GenerativeModel('gemini-pro-latest')
                response = model.generate_content(prompt)
                ai_text = response.text
                cleaned_json = re.sub(r'```json|```', '', ai_text).strip()
                json_match = re.search(r'\[.*\]', cleaned_json, re.DOTALL)
                if json_match: cleaned_json = json_match.group(0)
                questions = json.loads(cleaned_json)
                return Response(questions)
            except Exception as e2:
                return Response({'error': f"AI xatoligi: {str(e2)}"}, status=500)
