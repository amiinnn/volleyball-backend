from django.contrib import admin
from .models import Team, Stadium, Game, Seat, Reservation

@admin.register(Team)
class TeamAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)
    list_per_page = 20
    actions = ['delete_selected']

@admin.register(Stadium)
class StadiumAdmin(admin.ModelAdmin):
    list_display = ('name', 'address', 'capacity', 'rows', 'columns')
    search_fields = ('name', 'address')
    list_per_page = 20
    actions = ['delete_selected']

class SeatInline(admin.TabularInline):
    model = Seat
    extra = 0
    fields = ('row', 'column', 'is_reserved')
    can_delete = True
    show_change_link = True

@admin.register(Game)
class GameAdmin(admin.ModelAdmin):
    list_display = ('home_team', 'away_team', 'stadium', 'game_time', 'ticket_price', 'is_upcoming')
    list_filter = ('game_time', 'stadium')
    search_fields = ('home_team__name', 'away_team__name', 'stadium__name')
    date_hierarchy = 'game_time'
    list_per_page = 20
    inlines = [SeatInline]
    actions = ['delete_selected']
    
    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:  # Only for new games
            # Create 8x8 matrix of seats
            for row in range(8):
                for column in range(8):
                    Seat.objects.get_or_create(
                        game=obj,
                        row=row,
                        column=column,
                        defaults={'is_reserved': False}
                    )

@admin.register(Seat)
class SeatAdmin(admin.ModelAdmin):
    list_display = ('game', 'row', 'column', 'is_reserved')
    list_filter = ('game', 'is_reserved')
    search_fields = ('game__home_team__name', 'game__away_team__name')
    list_per_page = 50
    actions = ['delete_selected']

class SeatInReservationInline(admin.TabularInline):
    model = Reservation.seats.through
    extra = 0
    can_delete = True
    show_change_link = True
    verbose_name = "Seat"
    verbose_name_plural = "Seats"

@admin.register(Reservation)
class ReservationAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'game', 'status', 'total_price', 'tax_amount', 'final_price', 'reservation_time')
    list_filter = ('status', 'game', 'reservation_time')
    search_fields = ('user__email', 'game__home_team__name', 'game__away_team__name')
    date_hierarchy = 'reservation_time'
    list_per_page = 20
    actions = ['delete_selected']
    inlines = [SeatInReservationInline]

    def get_seats_display(self, obj):
        return ", ".join([f"Row {seat.row}, Col {seat.column}" for seat in obj.seats.all()])
    get_seats_display.short_description = "Reserved Seats" 