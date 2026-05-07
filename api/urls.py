from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import CourseViewSet, StudentViewSet, ActivityViewSet, ResourceViewSet, QuizViewSet, MeView, AIGenerateQuizView
from .views import CourseViewSet, StudentViewSet, ActivityViewSet, ResourceViewSet, QuizViewSet, QuizAttemptViewSet, MeView, AIGenerateQuizView

router = DefaultRouter()
router.register(r'courses', CourseViewSet)
router.register(r'students', StudentViewSet)
router.register(r'activities', ActivityViewSet)
router.register(r'resources', ResourceViewSet)
router.register(r'quizzes', QuizViewSet)
router.register(r'quiz-attempts', QuizAttemptViewSet)

urlpatterns = [
    path('', include(router.urls)),
    path('me/', MeView.as_view(), name='me'),
    path('generate-quiz/', AIGenerateQuizView.as_view(), name='generate_quiz'),
]
