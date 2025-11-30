from django.contrib import admin
from django.utils.html import format_html
from .models import Player, Fixture, PlayerAvailability, PlayerRole, SquadSelection, Season, PlayerSeasonStats, MonthDeadline

@admin.register(Season)
class SeasonAdmin(admin.ModelAdmin):
    list_display = ('name', 'start_date', 'end_date', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('name',)
    ordering = ('-start_date',)
    
    def save_model(self, request, obj, form, change):
        if obj.is_active:
            # Deactivate other active seasons
            Season.objects.filter(is_active=True).exclude(pk=obj.pk).update(is_active=False)
        super().save_model(request, obj, form, change)

@admin.register(PlayerSeasonStats)
class PlayerSeasonStatsAdmin(admin.ModelAdmin):
    list_display = ('player', 'season', 'games_played', 'updated_at')
    list_filter = ('season', 'player')
    search_fields = ('player__name', 'season__name')
    ordering = ('-season__start_date', 'player__name')
    readonly_fields = ('created_at', 'updated_at')

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing existing object
            return self.readonly_fields + ('player', 'season')
        return self.readonly_fields

@admin.register(SquadSelection)
class SquadSelectionAdmin(admin.ModelAdmin):
    list_display = ('fixture', 'get_selected_players_count', 'get_selected_players_list', 'get_last_updated', 'updated_by')
    list_filter = ('fixture', 'last_updated', 'updated_by')
    search_fields = ('fixture__match_name', 'updated_by__username', 'selected_players')
    readonly_fields = ('last_updated', 'get_selected_players_display')
    fieldsets = (
        ('Match Information', {
            'fields': ('fixture', 'last_updated')
        }),
        ('Squad Details', {
            'fields': ('selected_players', 'get_selected_players_display', 'updated_by')
        }),
    )

    def get_selected_players_count(self, obj):
        count = len(obj.selected_players)
        return format_html('<span style="font-weight: bold;">{}</span> players', count)
    get_selected_players_count.short_description = 'Squad Size'

    def get_selected_players_list(self, obj):
        if not obj.selected_players:
            return '-'
        return format_html('<br>'.join(obj.selected_players))
    get_selected_players_list.short_description = 'Selected Players'

    def get_last_updated(self, obj):
        return obj.get_last_updated_display()
    get_last_updated.short_description = 'Last Updated'
    get_last_updated.admin_order_field = 'last_updated'

    def get_readonly_fields(self, request, obj=None):
        if obj:  # Editing an existing object
            return self.readonly_fields + ('fixture',)
        return self.readonly_fields

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        # Update games played count for selected players
        if obj.fixture.season:
            for player_name in obj.selected_players:
                try:
                    player = Player.objects.get(name=player_name)
                    stats, created = PlayerSeasonStats.objects.get_or_create(
                        player=player,
                        season=obj.fixture.season
                    )
                    if created or not change:  # Only increment if new selection or new record
                        stats.games_played += 1
                        stats.save()
                except Player.DoesNotExist:
                    continue

@admin.register(MonthDeadline)
class MonthDeadlineAdmin(admin.ModelAdmin):
    list_display = ('get_month_year_display', 'season', 'deadline_date', 'is_locked', 'deadline_status', 'created_by', 'created_at')
    list_filter = ('season', 'is_locked', 'year', 'month')
    search_fields = ('season__name', 'created_by__username')
    ordering = ('-year', '-month')
    readonly_fields = ('created_at', 'updated_at')
    
    def get_month_year_display(self, obj):
        month_names = ['January', 'February', 'March', 'April', 'May', 'June', 
                       'July', 'August', 'September', 'October', 'November', 'December']
        return f"{month_names[obj.month-1]} {obj.year}"
    get_month_year_display.short_description = 'Month/Year'
    
    def deadline_status(self, obj):
        status = obj.status
        if status == 'locked':
            return format_html('<span style="color: red; font-weight: bold;">Locked</span>')
        elif status == 'deadline_passed':
            return format_html('<span style="color: red;">Deadline Passed</span>')
        elif status == 'approaching':
            return format_html('<span style="color: orange;">Approaching</span>')
        else:
            return format_html('<span style="color: green;">Open</span>')
    deadline_status.short_description = 'Status'

# Register other models
admin.site.register(Player)
admin.site.register(Fixture)
admin.site.register(PlayerAvailability)
admin.site.register(PlayerRole)