from django.contrib import admin
from .models import (Achievement, Badge, Challenge, ChallengeComment, MentorProfile,
                     MentorRequest, Organization, Solution, Task, Team, TeamMember,
                     TeamMessage, UserProfile)


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ("name", "organization_type", "website")
    list_filter = ("organization_type",)
    search_fields = ("name",)


@admin.register(Challenge)
class ChallengeAdmin(admin.ModelAdmin):
    list_display = ("title", "category", "status", "partner", "deadline", "created_at")
    list_filter = ("category", "status")
    search_fields = ("title", "summary", "description")


@admin.register(Solution)
class SolutionAdmin(admin.ModelAdmin):
    list_display = ("title", "challenge", "team_name", "status", "stage", "progress", "submitted_at")
    list_filter = ("status", "stage")
    search_fields = ("title", "team_name", "proposal")


admin.site.register([UserProfile, Team, TeamMember, Task, ChallengeComment, TeamMessage,
                     MentorProfile, MentorRequest, Badge, Achievement])
