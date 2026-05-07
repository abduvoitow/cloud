import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from django.contrib.auth.models import User
from api.models import Course, Activity, Student

def seed():
    # Clear existing data
    Student.objects.all().delete()
    Activity.objects.all().delete()
    Course.objects.all().delete()
    User.objects.filter(is_superuser=False).delete()
    User.objects.filter(username='admin').delete()

    # Create Admin superuser
    admin_user = User.objects.create_superuser('admin', 'admin@example.com', 'admin123', first_name='Admin')
    print(f"Admin yaratildi: admin / admin123")

    # Create Courses
    c1 = Course.objects.create(
        title="Google Cloud Asoslari",
        category="Cloud Computing",
        level="O'rta",
        description="Google Cloud platformasining asosiy xizmatlari haqida darslik.",
        modules=12, hours=24, progress=72,
        icon="☁️", color_gradient="linear-gradient(135deg,#1a1f3c,#0f3460)"
    )
    c2 = Course.objects.create(
        title="AI va Machine Learning",
        category="Sun'iy Intellekt",
        level="O'rta",
        description="Sun'iy intellekt va mashinali o'rganish asoslari.",
        modules=18, hours=36, progress=45,
        icon="🤖", color_gradient="linear-gradient(135deg,#1a3a1a,#0d5016)"
    )
    c3 = Course.objects.create(
        title="Cloud Security Asoslari",
        category="Kiberxavfsizlik",
        level="Oliy",
        description="Bulutli xavfsizlik va ma'lumotlar himoyasi.",
        modules=10, hours=20, progress=88,
        icon="🔐", color_gradient="linear-gradient(135deg,#3a1a0f,#6b2d0f)"
    )

    # Create Activities
    Activity.objects.create(title='"Cloud Computing" kursi yangilandi', type='Kurs', icon='📚', color='blue')
    Activity.objects.create(title='AI test generatsiya qilindi (20 ta)', type='Test', icon='📝', color='green')
    Activity.objects.create(title="8 ta yangi talaba ro'yxatdan o'tdi", type='Talaba', icon='👥', color='yellow')

    # Create Student users (username / parol bilan)
    students_data = [
        {"name": "Alisher Karimov",   "username": "alisher",  "password": "student123", "course": c1, "result": 88},
        {"name": "Dilnoza Yusupova",  "username": "dilnoza",  "password": "student123", "course": c2, "result": 74},
        {"name": "Bobur Toshmatov",   "username": "bobur",    "password": "student123", "course": c3, "result": 95},
    ]

    for s in students_data:
        u = User.objects.create_user(
            username=s["username"],
            password=s["password"],
            first_name=s["name"],
            is_staff=False
        )
        student = Student.objects.create(
            user=u,
            name=s["name"],
            result=s["result"],
            status="Faol"
        )
        # Create Enrollment
        from api.models import Enrollment
        Enrollment.objects.create(student=student, course=s["course"], progress=s["result"])
        print(f"Talaba yaratildi: {s['username']} / {s['password']}  - {s['name']}")

    print("\nMa'lumotlar bazasi muvaffaqiyatli to'ldirildi!")
    print("==============================================")
    print("Admin: admin / admin123")
    print("Talabalar: alisher / dilnoza / bobur  - parol: student123")

if __name__ == '__main__':
    seed()
