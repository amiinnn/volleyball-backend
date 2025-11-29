from django.urls import path
from .views import RegisterView, LoginView, ResetPasswordView

urlpatterns = [
    path('register/', RegisterView.as_view()),
    path('login/', LoginView.as_view()),
    path('reset-password/', ResetPasswordView.as_view()),
]
