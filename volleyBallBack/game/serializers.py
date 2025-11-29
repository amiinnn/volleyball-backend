from rest_framework import serializers
from .models import Team, Stadium, Game, Seat, Reservation
from django.db import transaction

class TeamSerializer(serializers.ModelSerializer):
    class Meta:
        model = Team
        fields = ['id', 'name', 'description']

class StadiumSerializer(serializers.ModelSerializer):
    class Meta:
        model = Stadium
        fields = ['id', 'name', 'address', 'capacity', 'rows', 'columns']

class GameListSerializer(serializers.ModelSerializer):
    home_team = TeamSerializer(read_only=True)
    away_team = TeamSerializer(read_only=True)
    stadium = StadiumSerializer(read_only=True)
    is_upcoming = serializers.BooleanField(read_only=True)

    class Meta:
        model = Game
        fields = ['id', 'home_team', 'away_team', 'stadium', 'game_time', 'ticket_price', 'is_upcoming']

class SeatSerializer(serializers.ModelSerializer):
    class Meta:
        model = Seat
        fields = ['id', 'game', 'row', 'column', 'is_reserved']
        read_only_fields = ['game', 'is_reserved']

class GameDetailSerializer(serializers.ModelSerializer):
    home_team = TeamSerializer(read_only=True)
    away_team = TeamSerializer(read_only=True)
    stadium = StadiumSerializer(read_only=True)
    seats = serializers.SerializerMethodField()
    is_upcoming = serializers.BooleanField(read_only=True)

    class Meta:
        model = Game
        fields = ['id', 'home_team', 'away_team', 'stadium', 'game_time', 'ticket_price', 'seats', 'is_upcoming']

    def get_seats(self, obj):
        # Return a 2D matrix (8x8) of seat information
        seat_matrix = []
        
        # Create seats if they don't exist
        for row in range(8):
            seat_row = []
            for column in range(8):
                try:
                    # Try to get existing seat first
                    seat = Seat.objects.filter(game=obj, row=row, column=column).first()
                    if not seat:
                        # Create new seat if it doesn't exist
                        seat = Seat.objects.create(
                            game=obj,
                            row=row,
                            column=column,
                            is_reserved=False
                        )
                    
                    # Calculate virtual ID (1-64) from row and column
                    virtual_id = (row * 8) + column + 1
                    
                    seat_data = {
                        'id': virtual_id,
                        'row': row,
                        'column': column,
                        'is_reserved': seat.is_reserved
                    }
                    seat_row.append(seat_data)
                except Exception as e:
                    # If there's any error creating/getting a seat, use a placeholder
                    virtual_id = (row * 8) + column + 1
                    seat_data = {
                        'id': virtual_id,
                        'row': row,
                        'column': column,
                        'is_reserved': False
                    }
                    seat_row.append(seat_data)
            seat_matrix.append(seat_row)
        return seat_matrix

class SeatSelectionSerializer(serializers.Serializer):
    game_id = serializers.IntegerField()
    seat_ids = serializers.ListField(
        child=serializers.IntegerField(),
        allow_empty=False
    )

    def validate_game_id(self, value):
        try:
            game = Game.objects.get(pk=value)
            if not game.is_upcoming:
                raise serializers.ValidationError("This game has already passed and seats cannot be reserved.")
            return value
        except Game.DoesNotExist:
            raise serializers.ValidationError("Game not found.")

    def validate_seat_ids(self, value):
        if not value:
            raise serializers.ValidationError("At least one seat must be selected.")
        # Validate that seat IDs are between 1 and 64
        for seat_id in value:
            if not (1 <= seat_id <= 64):
                raise serializers.ValidationError(f"Seat ID {seat_id} is invalid. Must be between 1 and 64.")
        return value

    def validate(self, data):
        game_id = data['game_id']
        seat_ids = data['seat_ids']
        
        try:
            game = Game.objects.get(pk=game_id)
            # Convert virtual IDs to row and column
            for seat_id in seat_ids:
                row = (seat_id - 1) // 8
                column = (seat_id - 1) % 8
                try:
                    seat = Seat.objects.get(game=game, row=row, column=column)
                    if seat.is_reserved:
                        raise serializers.ValidationError({"seat_ids": f"Seat with ID {seat_id} is already reserved."})
                except Seat.DoesNotExist:
                    raise serializers.ValidationError({"seat_ids": f"Seat with ID {seat_id} does not exist for this game."})
        except Game.DoesNotExist:
            raise serializers.ValidationError("Game not found.")
        
        return data

class ReservationCreateSerializer(serializers.ModelSerializer):
    seat_ids = serializers.ListField(
        child=serializers.IntegerField(),
        allow_empty=False
    )
    
    class Meta:
        model = Reservation
        fields = ['id', 'game', 'seat_ids', 'total_price', 'tax_amount', 'final_price', 'status']
        read_only_fields = ['id', 'total_price', 'tax_amount', 'final_price', 'status']

    def validate(self, data):
        game = data['game']
        seat_ids = data['seat_ids']
        
        # Validate that seat IDs are between 1 and 64
        for seat_id in seat_ids:
            if not (1 <= seat_id <= 64):
                raise serializers.ValidationError({"seat_ids": f"شناسه صندلی {seat_id} نامعتبر است. باید بین 1 تا 64 باشد."})
            
            # Convert virtual ID to row and column
            row = (seat_id - 1) // 8
            column = (seat_id - 1) % 8
            
            try:
                seat = Seat.objects.get(game=game, row=row, column=column)
                if seat.is_reserved:
                    raise serializers.ValidationError({"seat_ids": f"صندلی با شناسه {seat_id} قبلاً رزرو شده است."})
            except Seat.DoesNotExist:
                # Create the seat if it doesn't exist
                seat = Seat.objects.create(game=game, row=row, column=column, is_reserved=False)
        
        return data

    @transaction.atomic
    def create(self, validated_data):
        seat_ids = validated_data.pop('seat_ids')
        game = validated_data['game']
        user = self.context['request'].user
        
        # Create reservation
        reservation = Reservation.objects.create(
            user=user,
            game=game,
            total_price=0,
            tax_amount=0,
            final_price=0,
            status='paid'
        )
        
        # Convert virtual IDs to actual seats and reserve them
        seats = []
        for seat_id in seat_ids:
            row = (seat_id - 1) // 8
            column = (seat_id - 1) % 8
            seat = Seat.objects.get(game=game, row=row, column=column)
            seat.is_reserved = True
            seat.save()
            seats.append(seat)
        
        # Add seats to reservation
        reservation.seats.set(seats)
        
        # Calculate prices
        seat_count = len(seats)
        reservation.total_price = game.ticket_price * seat_count
        reservation.tax_amount = int(reservation.total_price * 0.09)  # 9% tax
        reservation.final_price = reservation.total_price + reservation.tax_amount
        reservation.save()
        
        # Add seat_ids to the response data
        reservation.seat_ids = seat_ids
        
        return reservation

    def to_representation(self, instance):
        ret = super().to_representation(instance)
        # Include the original seat_ids in the response
        if hasattr(instance, 'seat_ids'):
            ret['seat_ids'] = instance.seat_ids
        return ret

class ReservationDetailSerializer(serializers.ModelSerializer):
    seats = SeatSerializer(many=True, read_only=True)
    game = GameListSerializer(read_only=True)
    
    class Meta:
        model = Reservation
        fields = ['id', 'user', 'game', 'seats', 'reservation_time', 'status', 
                'total_price', 'tax_amount', 'final_price']
        read_only_fields = ['id', 'user', 'game', 'seats', 'reservation_time', 
                        'total_price', 'tax_amount', 'final_price']

class PaymentSerializer(serializers.Serializer):
    reservation_id = serializers.IntegerField()

    def validate_reservation_id(self, value):
        try:
            reservation = Reservation.objects.get(pk=value)
            # Check if the reservation belongs to the current user
            if reservation.user != self.context['request'].user:
                raise serializers.ValidationError("This reservation does not belong to you.")
            # Check if the reservation is already paid
            if reservation.status == 'paid':
                raise serializers.ValidationError("This reservation has already been paid.")
            # Check if the reservation is cancelled
            if reservation.status == 'cancelled':
                raise serializers.ValidationError("This reservation has been cancelled and cannot be paid.")
            return value
        except Reservation.DoesNotExist:
            raise serializers.ValidationError("Reservation not found.") 