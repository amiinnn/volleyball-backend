from rest_framework import generics, status, permissions
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db import transaction
from django.utils.translation import gettext_lazy as _
from django.contrib.auth import get_user_model

from .models import Game, Seat, Reservation
from .serializers import (
    GameListSerializer, 
    GameDetailSerializer, 
    SeatSelectionSerializer, 
    ReservationCreateSerializer, 
    ReservationDetailSerializer,
    PaymentSerializer
)

class GameListView(generics.ListAPIView):
    """
    API endpoint to list all upcoming volleyball games
    """
    queryset = Game.objects.all().order_by('game_time')
    serializer_class = GameListSerializer
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        queryset = super().get_queryset()
        # Filter by upcoming games
        upcoming = self.request.query_params.get('upcoming', None)
        if upcoming == 'true':
            from django.utils import timezone
            queryset = queryset.filter(game_time__gt=timezone.now())
        return queryset

class GameDetailView(generics.RetrieveAPIView):
    """
    API endpoint to get details of a specific game including seat matrix
    """
    queryset = Game.objects.all()
    serializer_class = GameDetailSerializer
    permission_classes = [permissions.AllowAny]

class SeatSelectionView(APIView):
    """
    API endpoint to check availability and reserve seats
    """
    permission_classes = [permissions.AllowAny]  # Allow any user to access
    
    def post(self, request):
        serializer = SeatSelectionSerializer(data=request.data)
        if serializer.is_valid():
            game_id = serializer.validated_data['game_id']
            seat_ids = serializer.validated_data['seat_ids']
            
            try:
                game = Game.objects.get(pk=game_id)
                seats = Seat.objects.filter(id__in=seat_ids, game=game)
                
                # Calculate price
                seat_count = len(seat_ids)
                total_price = game.ticket_price * seat_count
                tax_amount = int(total_price * 0.09)  # 9% tax
                final_price = total_price + tax_amount
                
                return Response({
                    "status": "success",
                    "message": _("صندلی‌ها در دسترس هستند"),
                    "data": {
                        "game": GameListSerializer(game).data,
                        "seat_count": seat_count,
                        "total_price": total_price,
                        "tax_amount": tax_amount,
                        "final_price": final_price,
                    }
                }, status=status.HTTP_200_OK)
            except Game.DoesNotExist:
                return Response({
                    "status": "error",
                    "message": _("بازی مورد نظر یافت نشد.")
                }, status=status.HTTP_404_NOT_FOUND)
        return Response({
            "status": "error",
            "message": _("خطا در انتخاب صندلی"),
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST)

class ReservationCreateView(generics.CreateAPIView):
    """
    API endpoint to create a reservation
    """
    serializer_class = ReservationCreateSerializer
    permission_classes = [permissions.AllowAny]
    
    def create(self, request, *args, **kwargs):
        # Get the first user or create a default one if none exists
        User = get_user_model()
        user, created = User.objects.get_or_create(
            email="default@example.com",
            defaults={
                'full_name': 'Default User',
                'national_id': '1234567890',
                'phone': '09123456789',
                'is_active': True
            }
        )
        
        # Add user to request data
        request.user = user
        
        serializer = self.get_serializer(data=request.data, context={'request': request})
        serializer.is_valid(raise_exception=True)
        self.perform_create(serializer)
        headers = self.get_success_headers(serializer.data)
        
        return Response({
            "status": "success",
            "message": _("رزرو با موفقیت ایجاد شد"),
            "data": serializer.data
        }, status=status.HTTP_201_CREATED, headers=headers)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

class ReservationListView(generics.ListAPIView):
    """
    API endpoint to list reservations
    """
    serializer_class = ReservationDetailSerializer
    permission_classes = [permissions.AllowAny]
    
    def get_queryset(self):
        return Reservation.objects.all().order_by('-reservation_time')

class ReservationDetailView(generics.RetrieveAPIView):
    """
    API endpoint to get details of a specific reservation
    """
    serializer_class = ReservationDetailSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        return Reservation.objects.filter(user=self.request.user)

class PaymentView(APIView):
    """
    API endpoint to process payment for a reservation
    """
    permission_classes = [permissions.IsAuthenticated]
    
    @transaction.atomic
    def post(self, request):
        serializer = PaymentSerializer(data=request.data, context={'request': request})
        if serializer.is_valid():
            reservation_id = serializer.validated_data['reservation_id']
            
            try:
                reservation = Reservation.objects.get(pk=reservation_id, user=request.user)
                
                # In a real application, you would integrate with a payment gateway here
                # For this example, we'll just mark the payment as successful
                
                # Mark reservation as paid
                reservation.status = 'paid'
                reservation.save()
                
                # Mark seats as reserved
                reservation.seats.all().update(is_reserved=True)
                
                return Response({
                    "status": "success",
                    "message": _("پرداخت با موفقیت انجام شد"),
                    "data": {
                        "reservation_id": reservation.id,
                        "amount_paid": reservation.final_price,
                        "status": reservation.status
                    }
                }, status=status.HTTP_200_OK)
                
            except Reservation.DoesNotExist:
                return Response({
                    "status": "error",
                    "message": _("رزرو مورد نظر یافت نشد.")
                }, status=status.HTTP_404_NOT_FOUND)
                
        return Response({
            "status": "error",
            "message": _("خطا در پرداخت"),
            "errors": serializer.errors
        }, status=status.HTTP_400_BAD_REQUEST) 