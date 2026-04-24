from django.urls import include, path 
from django.contrib.auth import views as auth_views
from . import views
app_name = 'learning'
urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('signup/', views.signup_view, name='signup'),
    path('signin/', views.login_view, name='login'),
    path('login/', auth_views.LoginView.as_view(template_name='login.html'), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('login/', views.login_view, name='login'),
    path('signin/', views.login_view, name='login'),
    path('lesson/', views.lesson_view, name='lesson_view'),
    path('quiz/<int:lesson_id>/', views.quiz_view, name='quiz_view'),
    path('chat/', views.chat_view, name='chat'),
    path('profile/', views.profile_view, name='profile'),
    path('settings/', views.settings_view, name='settings'),
    path('notifications/', views.notifications_view, name='notifications'),
    path('subjects/', views.subjects_view, name='subjects'),
    path('subjects/<int:strand_id>/', views.strand_detail, name='strand_detail'),
    path('evaluate/', views.evaluate_answers, name='evaluate_answers'),
    path('teacher/', views.teacher_dashboard, name='teacher_dashboard'),
    path('parent/', views.parent_dashboard, name='parent_dashboard'),
    path('settings/update/', views.update_settings, name='update_settings'),
    path('teacher/upload/', views.upload_quiz, name='upload_quiz'),
    path('quizzes/', views.quizzes_view, name='quizzes'),
    path('quizzes/<int:quiz_id>/', views.take_quiz, name='take_quiz'),
    path('ai-tutor/', views.ai_tutor_view, name='ai_tutor'),
]