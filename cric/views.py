from django.shortcuts import render, redirect, get_object_or_404
from django.http import HttpResponse, JsonResponse
from .models import PlayerAvailability, Fixture, Player, SelectedSquad, SquadSelection, Season, PlayerSeasonStats, MonthDeadline
from .forms import PlayerSignUpForm
from django.contrib.auth import login, authenticate, logout
from django.contrib import messages
from django.contrib.auth.decorators import login_required
import json
from django.views.decorators.http import require_http_methods
from django.utils import timezone
from datetime import datetime, timedelta
from django.db.models import Count, Q
from calendar import month_name

# Create your views here.

def cric(request):
    return render(request, 'myprofile.html')

def PlayersAvailable(request):
    players = PlayerAvailability.objects.all()
    context = {'players': players}
    return render(request, 'cric/captains_panel.html', context)

def player_signup(request):
    if request.method == 'POST':
        form = PlayerSignUpForm(request.POST)
        if form.is_valid():
            # Create and save user (as inactive)
            user = form.save(commit=False)
            user.is_active = False  # Set user as inactive by default
            user.save()
            
            # Create Player
            Player.objects.create(
                user=user,
                name=form.cleaned_data['name'],
                email=form.cleaned_data['email'],
                player_role=form.cleaned_data['player_role'],
                contact_number=form.cleaned_data['contact_number']
            )
            
            # Add success message with more detailed information
            messages.success(request, 'Your account has been created successfully! The captain will review and activate your account soon. You will be able to log in once your account is activated.')
            
            # Redirect to login
            return redirect('login')
    else:
        form = PlayerSignUpForm()
    return render(request, 'cric/player_signup.html', {'form': form})

@login_required
def dugout(request):
    # Check if the user has an associated player and if that player is active
    try:
        player = request.user.player
        if not player.is_active:
            messages.warning(request, 'Your account is awaiting activation. The captain will review and activate your account soon.')
            logout(request)
            return redirect('login')
        
        # Get active season
        active_season = Season.objects.filter(is_active=True).first()
        
        # Get upcoming fixtures only for active season
        today = timezone.now().date()
        fixtures = Fixture.objects.filter(
            date__gte=today,
            season=active_season
        ).order_by('date') if active_season else []
        
        # Get player's availability for each fixture
        for fixture in fixtures:
            # Check if player has marked availability
            availability = PlayerAvailability.objects.filter(
                player=player,
                fixture=fixture
            ).first()
            
            fixture.player_available = availability.is_available if availability else None
            
            # Check if this is the next match
            fixture.is_next = fixture.date == fixtures[0].date if fixtures else False
            
            # Get squad if published
            try:
                squad_selection = SquadSelection.objects.get(fixture=fixture)
                fixture.squad_published = True
                fixture.squad = [{'name': name} for name in squad_selection.selected_players]
            except SquadSelection.DoesNotExist:
                fixture.squad_published = False
                fixture.squad = []
            
            # Check for month deadline
            try:
                month_deadline = MonthDeadline.objects.get(
                    season=active_season,
                    year=fixture.date.year,
                    month=fixture.date.month
                )
                fixture.has_deadline = True
                fixture.deadline_date = month_deadline.deadline_date
                fixture.is_locked = month_deadline.is_locked
                fixture.is_deadline_passed = month_deadline.is_deadline_passed
                fixture.deadline_status = month_deadline.status
            except MonthDeadline.DoesNotExist:
                fixture.has_deadline = False
        
        # Group fixtures by month
        fixtures_by_month = {}
        for fixture in fixtures:
            month_key = fixture.date.strftime('%Y-%m')
            month_name = fixture.date.strftime('%B %Y')
            
            if month_key not in fixtures_by_month:
                fixtures_by_month[month_key] = {
                    'name': month_name,
                    'fixtures': [],
                    'has_deadline': False
                }
            
            fixtures_by_month[month_key]['fixtures'].append(fixture)
            
            # If any fixture in the month has a deadline, mark the month as having a deadline
            if hasattr(fixture, 'has_deadline') and fixture.has_deadline:
                fixtures_by_month[month_key]['has_deadline'] = True
                fixtures_by_month[month_key]['deadline_date'] = fixture.deadline_date
                fixtures_by_month[month_key]['is_locked'] = fixture.is_locked
                fixtures_by_month[month_key]['is_deadline_passed'] = fixture.is_deadline_passed
                fixtures_by_month[month_key]['deadline_status'] = fixture.deadline_status
        
        # Convert to list and sort by month
        months_list = [{'key': k, **v} for k, v in fixtures_by_month.items()]
        months_list.sort(key=lambda x: x['key'])
        
        # Calculate statistics
        stats = calculate_player_stats(player)
        monthly_stats = calculate_monthly_stats(player)
        
        context = {
            'fixtures': fixtures,
            'months_list': months_list,
            'stats': stats,
            'monthly_stats': json.dumps(monthly_stats),
            'active_season': active_season
        }
        
        return render(request, 'cric/dugout.html', context)
        
    except Player.DoesNotExist:
        messages.error(request, 'Player profile not found.')
        logout(request)
        return redirect('login')

def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        user = authenticate(request, username=email, password=password)
        
        if user is not None:
            # Check if user has an associated player and if it's active
            try:
                player = user.player
                if not player.is_active:
                    messages.warning(request, 'Your account is awaiting activation. The captain will review and activate your account soon.')
                    return render(request, 'cric/login.html')
            except Player.DoesNotExist:
                messages.error(request, 'Player profile not found.')
                return render(request, 'cric/login.html')
            
            login(request, user)
            return redirect('dugout')
        else:
            messages.error(request, 'Invalid email or password.')
            
    return render(request, 'cric/login.html')

def logout_view(request):
    if request.method == 'POST':
        logout(request)
        return redirect('login')
    return redirect('login')

@login_required
def add_season(request):
    if request.method == 'POST':
        try:
            name = request.POST['season_name']
            start_date = request.POST['start_date']
            
            # Create new season without end date
            season = Season.objects.create(
                name=name,
                start_date=start_date,
                is_active=True  # This will automatically deactivate other seasons
            )
            
            messages.success(request, f'New season "{name}" has been started successfully!')
            
        except Exception as e:
            messages.error(request, f'Error creating season: {str(e)}')
        
        return redirect('captains_panel')
    return redirect('captains_panel')

@login_required
def end_season(request):
    if request.method == 'POST':
        try:
            active_season = Season.objects.get(is_active=True)
            active_season.is_active = False
            active_season.end_date = timezone.now().date()  # Set end date to current date
            active_season.save()
            
            messages.success(request, f'Season "{active_season.name}" has been ended successfully!')
            
        except Season.DoesNotExist:
            messages.error(request, 'No active season found.')
        except Exception as e:
            messages.error(request, f'Error ending season: {str(e)}')
        
        return redirect('captains_panel')
    return redirect('captains_panel')

def get_season_stats(season):
    """Helper function to get season statistics"""
    return {
        'total_matches': Fixture.objects.filter(season=season).count(),
        'total_players': PlayerSeasonStats.objects.filter(
            season=season,
            games_played__gt=0
        ).count()
    }

@login_required
def captains_panel(request):
    """
    Main view for the captain's panel.
    Displays upcoming matches and allows match management.
    """
    # Get active season and past seasons
    active_season = Season.objects.filter(is_active=True).first()
    past_seasons = Season.objects.filter(is_active=False).order_by('-end_date')
    
    # Get all fixtures ordered by date (chronologically)
    all_fixtures = Fixture.objects.all().order_by('date')
    
    # Add statistics to past seasons
    for season in past_seasons:
        stats = get_season_stats(season)
        season.total_matches = stats['total_matches']
        season.total_players = stats['total_players']
    
    # Filter fixtures for active season
    active_season_fixtures = []
    if active_season:
        active_season_fixtures = all_fixtures.filter(season=active_season)
    
    # Prepare data for past seasons
    past_seasons_data = []
    for season in past_seasons:
        season_fixtures = all_fixtures.filter(season=season)
        past_seasons_data.append({
            'season': season,
            'fixtures': season_fixtures
        })
    
    context = {
        'active_season_fixtures': active_season_fixtures,
        'past_seasons_data': past_seasons_data,
        'active_season': active_season,
        'past_seasons': past_seasons,
        'fixtures': all_fixtures,  # Keep for backward compatibility
    }
    
    return render(request, 'cric/captains_panel.html', context)

@login_required
def get_fixture_details(request, fixture_id):
    """
    AJAX view to get detailed fixture information
    including player availability and squad selection
    """
    try:
        fixture = Fixture.objects.get(id=fixture_id)
        
        # Get all players
        all_players = Player.objects.all()
        
        # Get players who marked themselves as available
        available_availabilities = PlayerAvailability.objects.filter(
            fixture=fixture,
            is_available=True
        )
        
        # Get IDs of players who have marked themselves as available
        available_player_ids = available_availabilities.values_list('player_id', flat=True)
        
        # Get all players who haven't marked themselves as available
        unavailable_players = all_players.exclude(id__in=available_player_ids)
        
        # Get squad selection if it exists
        try:
            squad_selection = SquadSelection.objects.get(fixture=fixture)
            selected_players = squad_selection.selected_players
            last_updated = squad_selection.last_updated
            updated_by = squad_selection.updated_by.get_full_name() if squad_selection.updated_by else 'Anonymous'
        except SquadSelection.DoesNotExist:
            selected_players = []
            last_updated = None
            updated_by = None
        
        # Get games played for each player in current season
        player_stats = PlayerSeasonStats.objects.filter(
            season=fixture.season,
            player__in=all_players
        ).values('player__name', 'games_played')
        
        # Create a dictionary for quick lookup
        games_played_dict = {stat['player__name']: stat['games_played'] for stat in player_stats}
        
        # Format the response data
        available_players = [
            {
                'name': avail.player.name,
                'games_played': games_played_dict.get(avail.player.name, 0)
            } 
            for avail in available_availabilities
        ]
        
        unavailable_players = [
            {
                'name': player.name,
                'games_played': games_played_dict.get(player.name, 0)
            } 
            for player in unavailable_players
        ]
        
        data = {
            'fixture': {
                'date': fixture.date.strftime('%d %b %Y'),
                'time': fixture.time.strftime('%H:%M'),
                'venue': fixture.location,
                'opposition': fixture.match_name,
            },
            'available_players': available_players,
            'unavailable_players': unavailable_players,
            'selected_players': selected_players,
            'last_updated': last_updated.isoformat() if last_updated else None,
            'updated_by': updated_by
        }
        
        return JsonResponse({'status': 'success', 'data': data})
        
    except Fixture.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Fixture not found'}, status=404)

#@login_required
def add_match(request):
    if request.method == 'POST':
        # Add match creation logic here
        # You can use your existing match creation code
        pass

@login_required
def add_fixture(request):
    if request.method == 'POST':
        try:
            # Get the active season
            active_season = Season.objects.filter(is_active=True).first()
            
            if not active_season:
                messages.error(request, 'No active season found. Please start a new season first.')
                return redirect('captains_panel')
            
            # Create fixture with the active season
            new_fixture = Fixture.objects.create(
                match_name=request.POST['match_name'],
                date=request.POST['date'],
                time=request.POST['time'],
                location=request.POST['location'],
                season=active_season  # Associate with active season
            )
            messages.success(request, 'Fixture added successfully!')
            return redirect('captains_panel')
        except Exception as e:
            messages.error(request, f'Error adding fixture: {str(e)}')
            return redirect('captains_panel')
    return redirect('captains_panel')

@require_http_methods(["GET", "POST"])
def squad_selection(request, fixture_id):
    try:
        fixture = Fixture.objects.get(id=fixture_id)
        
        if request.method == "POST":
            try:
                data = json.loads(request.body)
                new_selected_players = data.get('selected_players', [])
                
                # Get current squad selection if it exists
                try:
                    current_squad = SquadSelection.objects.get(fixture=fixture)
                    previous_selected_players = current_squad.selected_players
                except SquadSelection.DoesNotExist:
                    previous_selected_players = []
                
                # Find players added and removed
                added_players = set(new_selected_players) - set(previous_selected_players)
                removed_players = set(previous_selected_players) - set(new_selected_players)
                
                # Get Player objects for added and removed players
                affected_players = Player.objects.filter(name__in=list(added_players) + list(removed_players))
                
                # Get or create PlayerSeasonStats for each affected player
                for player in affected_players:
                    stat, created = PlayerSeasonStats.objects.get_or_create(
                        player=player,
                        season=fixture.season,
                        defaults={'games_played': 0}
                    )
                    
                    if player.name in added_players:
                        stat.games_played += 1
                    elif player.name in removed_players:
                        stat.games_played = max(0, stat.games_played - 1)  # Ensure it doesn't go below 0
                    
                    stat.save()
                
                # Update or create squad selection
                squad_selection, created = SquadSelection.objects.update_or_create(
                    fixture=fixture,
                    defaults={
                        'selected_players': new_selected_players,
                        'updated_by': request.user if request.user.is_authenticated else None
                    }
                )
                
                # Get updated games played counts for all players
                updated_stats = PlayerSeasonStats.objects.filter(
                    season=fixture.season,
                    player__in=Player.objects.all()
                ).select_related('player').values('player__name', 'games_played')
                
                games_played_dict = {stat['player__name']: stat['games_played'] for stat in updated_stats}
                
                return JsonResponse({
                    'status': 'success',
                    'data': {
                        'selected_players': squad_selection.selected_players,
                        'last_updated': squad_selection.last_updated.isoformat(),
                        'updated_by': squad_selection.updated_by.get_full_name() if squad_selection.updated_by else 'Anonymous',
                        'games_played': games_played_dict
                    }
                })
            except json.JSONDecodeError:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Invalid JSON data'
                }, status=400)
            except Exception as e:
                return JsonResponse({
                    'status': 'error',
                    'message': str(e)
                }, status=500)
            
        else:  # GET request
            try:
                squad_selection = SquadSelection.objects.get(fixture=fixture)
                data = {
                    'selected_players': squad_selection.selected_players,
                    'last_updated': squad_selection.last_updated.isoformat(),
                    'updated_by': squad_selection.updated_by.get_full_name() if squad_selection.updated_by else 'Anonymous'
                }
            except SquadSelection.DoesNotExist:
                data = {
                    'selected_players': [],
                    'last_updated': None,
                    'updated_by': None
                }
            
            return JsonResponse({
                'status': 'success',
                'data': data
            })
            
    except Fixture.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Fixture not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@require_http_methods(["GET"])
def get_all_players(request):
    """Get all players with their details and activation status"""
    players = Player.objects.all().select_related('player_role', 'user')
    
    players_data = [{
        'id': str(player.id),
        'name': player.name,
        'email': player.email,
        'role': player.player_role.role_name,
        'contact': player.contact_number or 'Not provided',
        'is_active': player.is_active,
        'signup_date': player.signup_date.strftime('%d %b %Y'),
    } for player in players]
    
    return JsonResponse({
        'status': 'success',
        'data': players_data
    })

@require_http_methods(["POST"])
def toggle_player_activation(request, player_id):
    """Activate or deactivate a player"""
    try:
        player = Player.objects.get(id=player_id)
        data = json.loads(request.body)
        action = data.get('action')
        
        if action == 'activate':
            player.is_active = True
            # Also activate the user account
            if player.user:
                player.user.is_active = True
                player.user.save()
        elif action == 'deactivate':
            player.is_active = False
            # Also deactivate the user account
            if player.user:
                player.user.is_active = False
                player.user.save()
        else:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid action'
            }, status=400)
        
        player.save()
        
        return JsonResponse({
            'status': 'success',
            'data': {
                'id': str(player.id),
                'is_active': player.is_active
            }
        })
        
    except Player.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Player not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@require_http_methods(["DELETE"])
def delete_player(request, player_id):
    """Delete a player and their user account"""
    try:
        player = Player.objects.get(id=player_id)
        
        # Delete associated user if exists
        if player.user:
            player.user.delete()  # This will cascade delete the player due to OneToOne relationship
        else:
            player.delete()
            
        return JsonResponse({
            'status': 'success',
            'message': 'Player deleted successfully'
        })
        
    except Player.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Player not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

@login_required
def toggle_availability(request, fixture_id):
    if request.method != 'POST':
        return JsonResponse({'status': 'error', 'message': 'Invalid request method'}, status=405)
    
    try:
        # Parse request data
        data = json.loads(request.body)
        is_available = data.get('is_available')
        
        # Get fixture and player
        fixture = Fixture.objects.get(id=fixture_id)
        player = request.user.player
        
        # Check if this fixture's month has a deadline
        fixture_date = fixture.date
        year = fixture_date.year
        month = fixture_date.month
        
        # Get active season
        active_season = Season.objects.filter(is_active=True).first()
        if not active_season:
            return JsonResponse({
                'status': 'error',
                'message': 'No active season found'
            }, status=400)
        
        # Check if there's a deadline for this month
        try:
            month_deadline = MonthDeadline.objects.get(
                season=active_season,
                year=year,
                month=month
            )
            
            # Check if month is locked
            if month_deadline.is_locked:
                return JsonResponse({
                    'status': 'error',
                    'message': 'This month has been locked by the captain. Availability changes are not allowed.'
                }, status=403)
            
            # Check if deadline has passed
            if month_deadline.is_deadline_passed:
                return JsonResponse({
                    'status': 'error',
                    'message': f'The deadline for this month has passed on {month_deadline.deadline_date.strftime("%d %b %Y %H:%M")}. Availability changes are not allowed.'
                }, status=403)
                
        except MonthDeadline.DoesNotExist:
            # No deadline set for this month, availability changes are allowed
            pass
        
        # Update or create availability
        availability, created = PlayerAvailability.objects.update_or_create(
            player=player,
            fixture=fixture,
            defaults={'is_available': is_available}
        )
        
        return JsonResponse({
            'status': 'success',
            'data': {
                'is_available': availability.is_available,
                'fixture_id': fixture_id
            }
        })
        
    except Fixture.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'Fixture not found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': str(e)
        }, status=500)

def calculate_player_stats(player):
    today = timezone.now().date()
    
    # Get upcoming games count
    upcoming_games = Fixture.objects.filter(date__gte=today).count()
    
    # Get active season and stats
    active_season = Season.objects.filter(is_active=True).first()
    current_season_name = active_season.name if active_season else "No Active Season"
    current_games_played = 0
    
    if active_season:
        season_stats = PlayerSeasonStats.objects.filter(
            player=player,
            season=active_season
        ).first()
        current_games_played = season_stats.games_played if season_stats else 0
    
    # Get all past seasons since player joined
    past_seasons = Season.objects.filter(
        is_active=False,
        start_date__gte=player.signup_date.date()
    ).order_by('-end_date')
    
    past_seasons_stats = []
    
    for season in past_seasons:
        # Get stats if they exist, otherwise default to 0 games played
        stats = PlayerSeasonStats.objects.filter(
            player=player,
            season=season
        ).first()
        
        # Get total games in the season
        total_games = Fixture.objects.filter(season=season).count()
        
        past_seasons_stats.append({
            'name': season.name,
            'games_played': stats.games_played if stats else 0,
            'total_games': total_games,
            'period': f"{season.start_date.strftime('%d %b %Y')} - {season.end_date.strftime('%d %b %Y') if season.end_date else 'Present'}"
        })
    
    return {
        'current_season': current_season_name,
        'games_played': current_games_played,
        'upcoming_games': upcoming_games,
        'past_seasons': past_seasons_stats
    }

def calculate_monthly_stats(player):
    # Get the last 6 months
    today = timezone.now().date()
    months = []
    values = []
    
    for i in range(5, -1, -1):
        # Calculate start and end of month
        target_month = today - timedelta(days=today.day - 1) - timedelta(days=30*i)
        month_start = target_month.replace(day=1)
        if target_month.month == 12:
            month_end = target_month.replace(year=target_month.year + 1, month=1, day=1) - timedelta(days=1)
        else:
            month_end = target_month.replace(month=target_month.month + 1, day=1) - timedelta(days=1)
        
        # Get availabilities for this month
        month_availabilities = PlayerAvailability.objects.filter(
            player=player,
            fixture__date__range=(month_start, month_end)
        )
        
        total = month_availabilities.count()
        available = month_availabilities.filter(is_available=True).count()
        
        # Calculate availability rate for the month
        rate = (available / total * 100) if total > 0 else 0
        
        months.append(month_name[target_month.month][:3])
        values.append(round(rate, 1))
    
    return {
        'labels': months,
        'values': values
    }

@login_required
def manage_month_deadline(request):
    """
    API endpoint for creating/updating month deadlines.
    """
    if request.method == 'POST':
        try:
            # Parse data from request
            data = json.loads(request.body) if request.body else request.POST
            
            year = int(data.get('year'))
            month = int(data.get('month'))
            deadline_date_str = data.get('deadline_date')
            deadline_time_str = data.get('deadline_time')
            is_locked = data.get('is_locked', False)
            
            # Ensure is_locked is treated as a boolean
            if isinstance(is_locked, str):
                is_locked = is_locked.lower() == 'true'
            elif isinstance(is_locked, int):
                is_locked = bool(is_locked)
            
            # Validate required fields
            if not all([year, month, deadline_date_str, deadline_time_str]):
                return JsonResponse({
                    'status': 'error',
                    'message': 'All fields are required: year, month, deadline_date, deadline_time'
                }, status=400)
            
            # Format the deadline datetime
            try:
                deadline_datetime = timezone.make_aware(
                    datetime.strptime(f"{deadline_date_str} {deadline_time_str}", "%Y-%m-%d %H:%M")
                )
            except ValueError:
                return JsonResponse({
                    'status': 'error',
                    'message': 'Invalid date or time format. Use YYYY-MM-DD for date and HH:MM for time.'
                }, status=400)
            
            # Get the active season
            active_season = Season.objects.filter(is_active=True).first()
            if not active_season:
                return JsonResponse({
                    'status': 'error',
                    'message': 'No active season found.'
                }, status=400)
            
            # Create or update the month deadline
            month_deadline, created = MonthDeadline.objects.update_or_create(
                season=active_season,
                year=year,
                month=month,
                defaults={
                    'deadline_date': deadline_datetime,
                    'is_locked': is_locked,
                    'created_by': request.user
                }
            )
            
            # Format response data
            month_names = ['January', 'February', 'March', 'April', 'May', 'June', 
                           'July', 'August', 'September', 'October', 'November', 'December']
                           
            response_data = {
                'id': month_deadline.id,
                'year': month_deadline.year,
                'month': month_deadline.month,
                'month_name': month_names[month_deadline.month - 1],
                'deadline_date': month_deadline.deadline_date.strftime('%Y-%m-%d %H:%M'),
                'is_locked': month_deadline.is_locked,
                'status': month_deadline.status,
                'created_by': month_deadline.created_by.username,
                'created_at': month_deadline.created_at.strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return JsonResponse({
                'status': 'success',
                'message': f"{'Created' if created else 'Updated'} deadline for {month_names[month-1]} {year}",
                'data': response_data
            })
            
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': f'Error managing deadline: {str(e)}'
            }, status=500)
    
    return JsonResponse({
        'status': 'error',
        'message': 'Only POST method is allowed'
    }, status=405)

@login_required
def toggle_month_deadline_lock(request, deadline_id):
    """
    Toggle the lock status of a month deadline.
    """
    if not request.user.is_staff and not request.user.is_superuser:
        return JsonResponse({
            'status': 'error',
            'message': 'You do not have permission to manage deadlines'
        }, status=403)
    
    try:
        deadline = get_object_or_404(MonthDeadline, id=deadline_id)
        deadline.is_locked = not deadline.is_locked
        deadline.save()
        
        return JsonResponse({
            'status': 'success',
            'message': f'Deadline {"locked" if deadline.is_locked else "unlocked"} successfully',
            'is_locked': deadline.is_locked,
            'status': deadline.status
        })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Error toggling deadline lock: {str(e)}'
        }, status=500)

@login_required
def get_month_deadlines(request):
    """
    Get all month deadlines for the active season.
    """
    active_season = Season.objects.filter(is_active=True).first()
    
    if not active_season:
        return JsonResponse({
            'status': 'error',
            'message': 'No active season found'
        }, status=404)
    
    deadlines = MonthDeadline.objects.filter(season=active_season).order_by('year', 'month')
    
    month_names = ['January', 'February', 'March', 'April', 'May', 'June', 
                   'July', 'August', 'September', 'October', 'November', 'December']
    
    deadlines_data = []
    for deadline in deadlines:
        deadlines_data.append({
            'id': deadline.id,
            'year': deadline.year,
            'month': deadline.month,
            'month_name': month_names[deadline.month - 1],
            'month_year': f"{month_names[deadline.month - 1]} {deadline.year}",
            'deadline_date': deadline.deadline_date.strftime('%Y-%m-%d %H:%M'),
            'is_locked': deadline.is_locked,
            'status': deadline.status,
            'created_by': deadline.created_by.username,
            'created_at': deadline.created_at.strftime('%Y-%m-%d %H:%M:%S')
        })
    
    return JsonResponse({
        'status': 'success',
        'data': deadlines_data
    })

@login_required
def get_month_deadline(request, year, month):
    """
    Get the deadline information for a specific month.
    """
    active_season = Season.objects.filter(is_active=True).first()
    
    if not active_season:
        return JsonResponse({
            'status': 'error',
            'message': 'No active season found'
        }, status=404)
    
    try:
        deadline = MonthDeadline.objects.get(season=active_season, year=year, month=month)
        
        month_names = ['January', 'February', 'March', 'April', 'May', 'June', 
                       'July', 'August', 'September', 'October', 'November', 'December']
        
        deadline_data = {
            'id': deadline.id,
            'year': deadline.year,
            'month': deadline.month,
            'month_name': month_names[deadline.month - 1],
            'deadline_date': deadline.deadline_date.strftime('%Y-%m-%d %H:%M'),
            'is_locked': deadline.is_locked,
            'status': deadline.status,
            'created_by': deadline.created_by.username,
            'created_at': deadline.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return JsonResponse({
            'status': 'success',
            'data': deadline_data
        })
        
    except MonthDeadline.DoesNotExist:
        return JsonResponse({
            'status': 'success',
            'data': None,
            'message': 'No deadline set for this month'
        })
    
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Error retrieving deadline: {str(e)}'
        }, status=500)

@login_required
def delete_month_deadline(request, year, month):
    """
    Delete a month deadline.
    """
    if request.method != 'POST':
        return JsonResponse({
            'status': 'error',
            'message': 'Only POST method is allowed'
        }, status=405)
    
    # Check if user has permission to manage deadlines
    if not request.user.is_staff and not request.user.is_superuser:
        return JsonResponse({
            'status': 'error',
            'message': 'You do not have permission to manage deadlines'
        }, status=403)
    
    try:
        # Get active season
        active_season = Season.objects.filter(is_active=True).first()
        if not active_season:
            return JsonResponse({
                'status': 'error',
                'message': 'No active season found'
            }, status=404)
        
        # Find and delete the deadline
        deadline = MonthDeadline.objects.filter(
            season=active_season,
            year=year,
            month=month
        )
        
        if deadline.exists():
            deadline.delete()
            return JsonResponse({
                'status': 'success',
                'message': f'Deadline for {month}/{year} has been removed'
            })
        else:
            return JsonResponse({
                'status': 'success',
                'message': 'No deadline found to remove'
            })
        
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Error deleting deadline: {str(e)}'
        }, status=500)

