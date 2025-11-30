from django.db import models
import uuid
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.utils import timezone

# Create your models here.


class PlayerRole(models.Model):
    role_name = models.CharField(max_length=100, unique=True)

    def __str__(self):
        return self.role_name

class Player(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True) 
    name = models.CharField(max_length=200)
    email = models.CharField(max_length=500)
    player_role = models.ForeignKey(PlayerRole, on_delete=models.CASCADE)
    contact_number = models.CharField(max_length=15, null=True, blank=True)
    id = models.UUIDField(default=uuid.uuid4, unique=True, primary_key=True, editable=False)
    is_active = models.BooleanField(default=False)  # New players start as inactive
    signup_date = models.DateTimeField(auto_now_add=True)  # Track when player signed up

    class Meta:
        ordering = ['-signup_date']  # Most recent signups first

    def __str__(self):
        return f"{self.name} - {self.player_role.role_name}"

class Season(models.Model):
    name = models.CharField(max_length=200)
    start_date = models.DateField()
    end_date = models.DateField(null=True, blank=True)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-start_date']

    def __str__(self):
        status = 'Active' if self.is_active else 'Completed'
        end_date_str = f" - {self.end_date}" if self.end_date else ""
        return f"{self.name} ({status}){end_date_str}"

    def clean(self):
        # Only validate end_date if it's provided
        if self.end_date and self.end_date <= self.start_date:
            raise ValidationError("End date must be after start date")
        
        # Check for active season when activating this one
        if self.is_active:
            active_seasons = Season.objects.filter(is_active=True).exclude(pk=self.pk)
            if active_seasons.exists():
                raise ValidationError("Another season is already active")

    def save(self, *args, **kwargs):
        self.full_clean()
        super().save(*args, **kwargs)
        
        # Create PlayerSeasonStats for all active players if this is a new season
        if self._state.adding:
            from .models import Player  # Import here to avoid circular import
            players = Player.objects.filter(is_active=True)
            stats_to_create = [
                PlayerSeasonStats(player=player, season=self)
                for player in players
            ]
            PlayerSeasonStats.objects.bulk_create(stats_to_create)

class PlayerSeasonStats(models.Model):
    player = models.ForeignKey('Player', on_delete=models.CASCADE)
    season = models.ForeignKey(Season, on_delete=models.CASCADE)
    games_played = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['player', 'season']
        verbose_name = 'Player Season Statistics'
        verbose_name_plural = 'Player Season Statistics'

    def __str__(self):
        return f"{self.player.name} - {self.season.name} - {self.games_played} games"

class Fixture(models.Model):
    match_name = models.CharField(max_length=200, null=True, blank=True)
    date = models.DateField(null=True, blank=True)
    time = models.TimeField(null=True, blank=True)
    location = models.CharField(max_length=200, null=True, blank=True)
    season = models.ForeignKey(Season, on_delete=models.CASCADE, null=True)

    def __str__(self):
        return f"{self.match_name} on {self.date} at {self.time}"

    def save(self, *args, **kwargs):
        # If no season is set, assign to active season
        if not self.season:
            active_season = Season.objects.filter(is_active=True).first()
            if active_season:
                self.season = active_season
        super().save(*args, **kwargs)

class PlayerAvailability(models.Model):
    player = models.ForeignKey(Player, on_delete=models.CASCADE)
    fixture = models.ForeignKey(Fixture, on_delete=models.CASCADE)
    is_available = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.player.name} - {self.fixture.match_name} - {'Available' if self.is_available else 'Not Available'}"

class SelectedSquad(models.Model):
    fixture = models.ForeignKey(Fixture, on_delete=models.CASCADE)
    players = models.JSONField()  # Stores the list of players
    created_by = models.ForeignKey(User, on_delete=models.CASCADE)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ['fixture']

class SquadSelection(models.Model):
    fixture = models.ForeignKey('Fixture', on_delete=models.CASCADE)
    selected_players = models.JSONField(default=list)
    last_updated = models.DateTimeField(auto_now=True)
    updated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)

    class Meta:
        unique_together = ['fixture']
        verbose_name = 'Squad Selection'
        verbose_name_plural = 'Squad Selections'
        ordering = ['-last_updated']

    def __str__(self):
        return f"Squad for {self.fixture} ({len(self.selected_players)} players)"

    def get_selected_players_display(self):
        """Returns a formatted string of selected players"""
        if not self.selected_players:
            return "No players selected"
        return ", ".join(self.selected_players)

    def get_last_updated_display(self):
        """Returns a formatted last updated time"""
        if not self.last_updated:
            return "Never"
        return self.last_updated.strftime("%d %b %Y %H:%M")

class MonthDeadline(models.Model):
    season = models.ForeignKey('Season', on_delete=models.CASCADE)
    year = models.IntegerField()  # Store year (e.g., 2025)
    month = models.IntegerField()  # Store month (1-12)
    deadline_date = models.DateTimeField()  # When availability submissions close
    is_locked = models.BooleanField(default=False)  # Manual override to lock/unlock
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ('season', 'year', 'month')
        
    def __str__(self):
        from calendar import month_name
        return f"{month_name[self.month]} {self.year} - {self.season.name}"
    
    @property
    def is_deadline_passed(self):
        return timezone.now() > self.deadline_date
    
    @property
    def status(self):
        if self.is_locked:
            return "locked"
        
        if self.is_deadline_passed:
            return "deadline_passed"
            
        time_remaining = self.deadline_date - timezone.now()
        hours_remaining = time_remaining.total_seconds() / 3600
        
        if hours_remaining <= 48:
            return "approaching"
        
        return "open"
