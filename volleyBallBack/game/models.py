from django.db import models
from django.core.validators import MinValueValidator, MaxValueValidator
from accounts.models import User
from django.utils import timezone
from django.utils.translation import gettext_lazy as _

class Team(models.Model):
    name = models.CharField(max_length=100, verbose_name="Team Name")
    description = models.TextField(blank=True, null=True, verbose_name="Description")

    class Meta:
        verbose_name = "Team"
        verbose_name_plural = "Teams"

    def __str__(self):
        return self.name

class Stadium(models.Model):
    name = models.CharField(max_length=100, verbose_name="Stadium Name")
    address = models.TextField(verbose_name="Address")
    capacity = models.PositiveIntegerField(verbose_name="Capacity")
    rows = models.PositiveIntegerField(default=8, verbose_name="Number of Rows")
    columns = models.PositiveIntegerField(default=8, verbose_name="Number of Columns")

    class Meta:
        verbose_name = "Stadium"
        verbose_name_plural = "Stadiums"

    def __str__(self):
        return self.name

class Game(models.Model):
    home_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='home_games', verbose_name="Home Team")
    away_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='away_games', verbose_name="Away Team")
    stadium = models.ForeignKey(Stadium, on_delete=models.CASCADE, verbose_name="Stadium")
    game_time = models.DateTimeField(verbose_name="Game Time")
    ticket_price = models.PositiveIntegerField(verbose_name="Ticket Price")
    
    class Meta:
        verbose_name = "Game"
        verbose_name_plural = "Games"
        ordering = ['-game_time']

    def __str__(self):
        return f"{self.home_team} vs {self.away_team} - {self.game_time}"

    @property
    def is_upcoming(self):
        return self.game_time > timezone.now()

class Seat(models.Model):
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='seats', verbose_name="Game")
    row = models.PositiveIntegerField(verbose_name="Row")
    column = models.PositiveIntegerField(verbose_name="Column")
    is_reserved = models.BooleanField(default=False, verbose_name="Reserved")
    
    class Meta:
        verbose_name = "Seat"
        verbose_name_plural = "Seats"
        unique_together = ('game', 'row', 'column')
        ordering = ['row', 'column']

    def __str__(self):
        return f"Seat {self.row}-{self.column} ({self.game})"

class Reservation(models.Model):
    STATUS_CHOICES = (
        ('pending', 'Pending Payment'),
        ('paid', 'Paid'),
        ('cancelled', 'Cancelled'),
    )
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reservations', verbose_name="User")
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name='reservations', verbose_name="Game")
    seats = models.ManyToManyField(Seat, related_name='reservations', verbose_name="Seats")
    reservation_time = models.DateTimeField(auto_now_add=True, verbose_name="Reservation Time")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='paid', verbose_name="Status")
    total_price = models.PositiveIntegerField(verbose_name="Total Price")
    tax_amount = models.PositiveIntegerField(verbose_name="Tax Amount")
    final_price = models.PositiveIntegerField(verbose_name="Final Price")
    
    class Meta:
        verbose_name = "Reservation"
        verbose_name_plural = "Reservations"
        ordering = ['-reservation_time']

    def __str__(self):
        return f"Reservation {self.id} - User: {self.user.email} - Game: {self.game.id} - Status: {self.status}"
    
    def calculate_prices(self):
        seat_count = self.seats.count()
        self.total_price = self.game.ticket_price * seat_count
        self.tax_amount = int(self.total_price * 0.09)  # 9% tax
        self.final_price = self.total_price + self.tax_amount
        self.save() 