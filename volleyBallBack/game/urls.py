from django.urls import path
from .views import (
    GameListView, 
    GameDetailView, 
    SeatSelectionView, 
    ReservationCreateView,
    ReservationListView,
    ReservationDetailView,
    PaymentView
)

urlpatterns = [
    # Game endpoints
    path('games/', GameListView.as_view(), name='game-list'),
    path('games/<int:pk>/', GameDetailView.as_view(), name='game-detail'),
    
    # Seat selection endpoint
    path('seats/select/', SeatSelectionView.as_view(), name='seat-selection'),
    
    # Reservation endpoints
    path('reservations/', ReservationListView.as_view(), name='reservation-list'),
    path('reservations/create/', ReservationCreateView.as_view(), name='reservation-create'),
    path('reservations/<int:pk>/', ReservationDetailView.as_view(), name='reservation-detail'),
    
    # Payment endpoint
    path('payment/', PaymentView.as_view(), name='payment'),
] 