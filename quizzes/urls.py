from django.urls import path

from . import views

app_name = 'quizzes'
urlpatterns = [
    path('<int:pk>/', views.TakeQuizView.as_view(), name='take'),
    path('attempts/<int:pk>/', views.ResultView.as_view(), name='result'),
    path('module/<int:module_id>/create/', views.QuizCreateView.as_view(), name='create'),
    path('<int:pk>/edit/', views.QuizUpdateView.as_view(), name='edit'),
    path('<int:pk>/delete/', views.QuizDeleteView.as_view(), name='delete'),
    path('<int:pk>/results/', views.ResultListView.as_view(), name='results'),
    path('<int:pk>/results/<int:user_id>/reset/', views.ResetAttemptsView.as_view(), name='reset'),
    path(
        '<int:quiz_id>/questions/create/', views.QuestionEditView.as_view(), name='question_create'
    ),
    path('questions/<int:pk>/', views.QuestionEditView.as_view(), name='question_edit'),
    path('questions/<int:pk>/delete/', views.QuestionDeleteView.as_view(), name='question_delete'),
]
