from django.urls import path
from . import views


urlpatterns = [
    path('profile/', views.cric, name="profile"),
    path('captains-panel/', views.captains_panel, name='captains_panel'),
   # path('login/', views.loginUser, name='login'),
   # path('logout/', views.logoutUser, name='logout'),
    path('signup/', views.player_signup, name='signup'),
    path('dugout/', views.dugout, name='dugout'),
    
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    
    path('fixture-details/<int:fixture_id>/', views.get_fixture_details, name='fixture_details'),
    path('add-match/', views.add_match, name='add_match'),
    path('add-fixture/', views.add_fixture, name='add_fixture'),
    path('squad-selection/<int:fixture_id>/', views.squad_selection, name='squad_selection'),
    path('players/', views.get_all_players, name='get_all_players'),
    path('players/<uuid:player_id>/activate/', views.toggle_player_activation, name='toggle_player_activation'),
    path('players/<uuid:player_id>/delete/', views.delete_player, name='delete_player'),
    path('toggle-availability/<int:fixture_id>/', views.toggle_availability, name='toggle_availability'),
    
    # Season management URLs
    path('add-season/', views.add_season, name='add_season'),
    path('end-season/', views.end_season, name='end_season'),
    
    # Month deadline management URLs
    path('month-deadlines/', views.get_month_deadlines, name='get_month_deadlines'),
    path('month-deadline/<int:year>/<int:month>/', views.get_month_deadline, name='get_month_deadline'),
    path('month-deadline/<int:year>/<int:month>/delete/', views.delete_month_deadline, name='delete_month_deadline'),
    path('manage-month-deadline/', views.manage_month_deadline, name='manage_month_deadline'),
    path('toggle-month-deadline-lock/<int:deadline_id>/', views.toggle_month_deadline_lock, name='toggle_month_deadline_lock'),
]