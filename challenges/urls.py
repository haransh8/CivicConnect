from django.contrib.auth.views import LogoutView
from django.urls import path
from . import views

urlpatterns = [
    path("", views.entry, name="home"),
    path("welcome/", views.welcome, name="welcome"),
    path("challenges/", views.challenge_list, name="challenge_list"),
    path("login/", views.sign_in, name="login"),
    path("register/", views.register_view, name="register"),
    path("logout/", LogoutView.as_view(next_page="login"), name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile_view, name="profile"),
    path("leaderboard/", views.leaderboard, name="leaderboard"),
    path("challenges/new/", views.create_challenge, name="create_challenge"),
    path("challenges/<int:pk>/", views.challenge_detail, name="challenge_detail"),
    path("challenges/<int:pk>/comments/", views.add_comment, name="add_comment"),
    path("challenges/<int:pk>/solutions/new/", views.submit_solution, name="submit_solution"),
    path("teams/", views.team_list, name="team_list"),
    path("teams/new/", views.create_team, name="create_team"),
    path("teams/<int:pk>/", views.team_detail, name="team_detail"),
    path("teams/<int:pk>/updates/", views.team_updates, name="team_updates"),
    path("teams/<int:pk>/messages/", views.add_team_message, name="add_team_message"),
    path("teams/<int:pk>/tasks/", views.add_task, name="add_task"),
    path("teams/<int:pk>/tasks/<int:task_pk>/move/", views.move_task, name="move_task"),
    path("teams/<int:pk>/members/", views.invite_team_member, name="invite_team_member"),
    path("mentors/", views.mentor_list, name="mentor_list"),
    path("mentors/<int:pk>/request/", views.request_mentor, name="request_mentor"),
    path("mentors/requests/<int:pk>/respond/", views.respond_mentor_request, name="respond_mentor_request"),
]
