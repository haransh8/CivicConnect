from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Q, Sum
from django.http import HttpResponseBadRequest, HttpResponseForbidden, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from .forms import (ChallengeForm, CommentForm, MentorReplyForm, MentorRequestForm, ProfileForm,
                    SignInForm, SignUpForm, SolutionForm, TaskForm, TeamForm, TeamMemberForm, TeamMessageForm)
from .models import (Achievement, Badge, Challenge, MentorProfile, MentorRequest, Organization,
                     Solution, Task, Team, TeamMember, UserProfile)
from .signals import sync_badges_for_profile


DEMO_ACCOUNT_ORDER = ["dev_student", "maya_research", "leena_partner", "noor_mentor", "demo_admin"]


def _safe_next_url(request):
    """Return a validated local redirect target from POST/GET `next`, or None."""
    next_url = request.POST.get("next") or request.GET.get("next")
    if next_url and url_has_allowed_host_and_scheme(
        url=next_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return next_url
    return None


def _demo_accounts_context():
    """Return local synthetic demo accounts when running in DEBUG mode."""
    if not settings.DEBUG:
        return []
    profiles_by_username = {
        profile.user.username: profile
        for profile in UserProfile.objects.filter(user__username__in=DEMO_ACCOUNT_ORDER)
        .select_related("user", "organization", "user__mentor_profile")
    }
    accounts = []
    for username in DEMO_ACCOUNT_ORDER:
        profile = profiles_by_username.get(username)
        if not profile:
            continue
        is_mentor = hasattr(profile.user, "mentor_profile")
        preview_role = "mentor" if is_mentor else profile.role
        display_name = profile.user.get_full_name() or username
        initials = "".join(part[0] for part in display_name.split()[:2]).upper()
        accounts.append({
            "username": username,
            "name": display_name,
            "initials": initials,
            "role": "Mentor" if is_mentor else profile.get_role_display(),
            "preview_role": preview_role,
            "organization": profile.organization.name if profile.organization else "CivicConnect Core",
            "points": profile.points,
        })
    return accounts


def _auth_platform_stats():
    """Return live platform counters displayed on the standalone auth pages."""
    return {
        "challenges": Challenge.objects.count(),
        "partners": Organization.objects.count(),
        "teams": Team.objects.count(),
    }


def welcome(request):
    """Render the interactive animated CivicConnect landing page."""
    return render(request, "challenges/welcome.html", {
        "stats": {
            "challenges": Challenge.objects.count(),
            "partners": Organization.objects.count(),
            "solutions": Solution.objects.filter(status__in=["submitted", "selected"]).count(),
            "teams": Team.objects.count(),
        },
        "organizations": Organization.objects.order_by("name"),
        "featured_challenges": Challenge.objects.filter(status__in=[Challenge.Status.OPEN, Challenge.Status.IN_PROGRESS]).select_related("partner")[:3],
    })


def entry(request):
    """Present the separate login page first when opening the website."""
    if request.user.is_authenticated:
        return redirect("challenge_list")
    return redirect("login")


def sign_in(request):
    """Render the standalone animated sign-in page and handle authentication."""
    next_url = _safe_next_url(request)
    if request.user.is_authenticated:
        return redirect(next_url or "challenge_list")

    login_form = SignInForm(request, data=request.POST or None)
    if request.method == "POST" and login_form.is_valid():
        user = login_form.get_user()
        auth_login(request, user)
        request.session.set_expiry(1209600 if login_form.cleaned_data.get("remember_me") else 0)
        messages.success(request, f"Welcome back, {user.first_name or user.username}!")
        return redirect(next_url or "challenge_list")

    return render(request, "challenges/login.html", {
        "login_form": login_form,
        "next_url": next_url or "",
        "platform_stats": _auth_platform_stats(),
        "demo_accounts": _demo_accounts_context(),
    })


def register_view(request):
    """Render the standalone registration page and provision new member accounts."""
    next_url = _safe_next_url(request)
    if request.user.is_authenticated:
        return redirect(next_url or "challenge_list")

    signup_form = SignUpForm(request.POST or None)
    if request.method == "POST" and signup_form.is_valid():
        user = signup_form.save()
        auth_login(request, user)
        messages.success(request, "Account created. Welcome to CivicConnect!")
        return redirect(next_url or "challenge_list")

    return render(request, "challenges/register.html", {
        "signup_form": signup_form,
        "next_url": next_url or "",
        "platform_stats": _auth_platform_stats(),
    })


def _recommended_challenges(profile, limit=4):
    """Return active challenges ranked by overlap with the user's skills and interests."""
    active_challenges = Challenge.objects.filter(status__in=[Challenge.Status.OPEN, Challenge.Status.IN_PROGRESS]).select_related("partner")
    keywords = [word.strip().lower() for word in f"{profile.skills},{profile.interests}".split(",") if word.strip()]
    recommendations = list(active_challenges)
    if keywords:
        recommendations.sort(
            key=lambda item: sum(word in f"{item.title} {item.summary} {item.description} {item.get_category_display()}".lower() for word in keywords),
            reverse=True,
        )
    return recommendations[:limit]


def _points_ring_context(profile):
    """Compute SVG progress ring metrics toward the next badge tier."""
    badges = list(Badge.objects.order_by("points_required"))
    next_badge = next((badge for badge in badges if badge.points_required > profile.points), None)
    prev_threshold = 0
    for badge in badges:
        if badge.points_required <= profile.points:
            prev_threshold = badge.points_required
    if next_badge:
        span = max(next_badge.points_required - prev_threshold, 1)
        percent = max(5, min(100, round(((profile.points - prev_threshold) / span) * 100)))
        points_to_next = next_badge.points_required - profile.points
    else:
        percent = 100 if profile.points > 0 else 0
        points_to_next = 0
    circumference = 264
    dashoffset = round(circumference * (1 - percent / 100), 1)
    return {
        "next_badge": next_badge,
        "ring_percent": percent,
        "ring_dashoffset": dashoffset,
        "points_to_next": points_to_next,
    }


def _team_membership(team, user):
    return TeamMember.objects.filter(team=team, user=user).first()


def _is_team_member(team, membership, user):
    return membership is not None or team.owner_id == user.id


def _is_team_lead(team, membership, user):
    return team.owner_id == user.id or (membership is not None and membership.role == TeamMember.Role.LEAD)


def profile_for(user):
    profile, _ = UserProfile.objects.get_or_create(user=user)
    if user.is_superuser and profile.role != UserProfile.Role.ADMINISTRATOR:
        profile.role = UserProfile.Role.ADMINISTRATOR
        profile.save(update_fields=["role"])
    return profile


def challenge_list(request):
    challenges = Challenge.objects.select_related("partner", "created_by").annotate(
        solution_count=Count("solutions", filter=Q(solutions__status__in=["submitted", "selected"]))
    )
    category, query = request.GET.get("category"), request.GET.get("q", "").strip()
    if category:
        challenges = challenges.filter(category=category)
    if query:
        challenges = challenges.filter(Q(title__icontains=query) | Q(summary__icontains=query) | Q(description__icontains=query) | Q(location__icontains=query))
    return render(request, "challenges/challenge_list.html", {
        "challenges": challenges, "selected_category": category, "query": query,
        "stats": {"challenges": Challenge.objects.count(), "partners": Organization.objects.count(), "solutions": Solution.objects.filter(status__in=["submitted", "selected"]).count()},
        "featured_solution": Solution.objects.filter(status=Solution.Status.SELECTED).select_related("challenge__partner").first(),
    })


def challenge_detail(request, pk):
    challenge = get_object_or_404(Challenge.objects.select_related("partner", "created_by"), pk=pk)
    return render(request, "challenges/challenge_detail.html", {
        "challenge": challenge,
        "solutions": challenge.solutions.select_related("submitted_by", "collaborating_organization", "team").filter(status__in=["submitted", "selected"]),
        "comments": challenge.comments.select_related("author", "author__profile").all(),
        "comment_form": CommentForm(),
    })


@login_required
@require_POST
def add_comment(request, pk):
    challenge = get_object_or_404(Challenge, pk=pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.challenge, comment.author = challenge, request.user
        comment.is_mentor_feedback = hasattr(request.user, "mentor_profile")
        comment.save()
        messages.success(request, "Comment posted to discussion.")
    return redirect(challenge)


@login_required
def dashboard(request):
    profile = profile_for(request.user)
    sync_badges_for_profile(profile)
    context = {
        "profile": profile, "role": profile.get_role_display(),
        "stats": {
            "total_challenges": Challenge.objects.count(),
            "active_projects": Solution.objects.exclude(stage=Solution.Stage.IDEA).count(),
            "submitted_solutions": Solution.objects.filter(status__in=[Solution.Status.SUBMITTED, Solution.Status.SELECTED]).count(),
            "collaborations": Team.objects.count(),
            "implemented": Solution.objects.filter(stage=Solution.Stage.IMPLEMENTED).count(),
        },
        "tasks": Task.objects.filter(assigned_to=request.user).select_related("team")[:6],
        "my_solutions": Solution.objects.filter(submitted_by=request.user).select_related("challenge")[:5],
        "my_teams": Team.objects.filter(members=request.user).select_related("challenge").distinct()[:5],
        "achievements": request.user.achievements.select_related("badge").order_by("badge__points_required"),
        **_points_ring_context(profile),
    }
    if profile.role in [UserProfile.Role.UNIVERSITY, UserProfile.Role.ORGANIZATION] and profile.organization:
        partner_challenges = Challenge.objects.filter(partner=profile.organization)
        context.update({"partner_challenges": partner_challenges[:6], "partner_stats": {
            "challenges": partner_challenges.count(), "solutions": Solution.objects.filter(challenge__partner=profile.organization).count(),
            "teams": Team.objects.filter(challenge__partner=profile.organization).count(),
        }})
    elif profile.role == UserProfile.Role.ADMINISTRATOR:
        context["stage_breakdown"] = Solution.objects.values("stage").annotate(total=Count("id")).order_by("stage")
        context["recent_requests"] = MentorRequest.objects.select_related("student", "mentor__user")[:5]
    else:
        context["recommendations"] = _recommended_challenges(profile)
    return render(request, "challenges/dashboard.html", context)


@login_required
def create_challenge(request):
    form = ChallengeForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        challenge = form.save(commit=False)
        challenge.created_by = request.user
        challenge.save()
        messages.success(request, "Challenge published to the opportunity board!")
        return redirect(challenge)
    return render(request, "challenges/form.html", {"form": form, "heading": "Post a societal challenge", "submit_label": "Publish challenge"})


@login_required
def submit_solution(request, pk):
    challenge = get_object_or_404(Challenge, pk=pk, status=Challenge.Status.OPEN)
    form = SolutionForm(request.POST or None, request.FILES or None)
    form.fields["team"].queryset = Team.objects.filter(challenge=challenge, members=request.user).distinct()
    if request.method == "POST" and form.is_valid():
        already_rewarded = Solution.objects.filter(challenge=challenge, submitted_by=request.user).exists()
        solution = form.save(commit=False)
        solution.challenge, solution.submitted_by = challenge, request.user
        solution.status, solution.stage, solution.progress = Solution.Status.SUBMITTED, Solution.Stage.REVIEW, 15
        solution.save()
        if not already_rewarded:
            profile = profile_for(request.user)
            profile.points += 75
            profile.save(update_fields=["points"])
            messages.success(request, "Solution submitted! +75 innovation points awarded.")
        else:
            messages.info(request, "Solution submitted! Innovation points are awarded once per challenge.")
        return redirect(challenge)
    return render(request, "challenges/form.html", {"form": form, "heading": f"Submit a solution: {challenge.title}", "submit_label": "Submit solution", "is_file_form": True})


@login_required
def team_list(request):
    teams = Team.objects.select_related("challenge", "owner").annotate(member_count=Count("members"))
    return render(request, "challenges/team_list.html", {"teams": teams})


@login_required
def create_team(request):
    form = TeamForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        team = form.save(commit=False)
        team.owner = request.user
        team.save()
        TeamMember.objects.get_or_create(team=team, user=request.user, defaults={"role": TeamMember.Role.LEAD})
        messages.success(request, f"Team '{team.name}' created!")
        return redirect("team_detail", pk=team.pk)
    return render(request, "challenges/form.html", {"form": form, "heading": "Create a collaboration team", "submit_label": "Create team"})


@login_required
def team_detail(request, pk):
    team = get_object_or_404(Team.objects.select_related("challenge", "owner"), pk=pk)
    membership = _team_membership(team, request.user)
    is_member = _is_team_member(team, membership, request.user)
    is_lead = _is_team_lead(team, membership, request.user)

    tasks = list(team.tasks.select_related("assigned_to").all())
    status_order = [code for code, _ in Task.Status.choices]
    kanban_columns = [
        {
            "status": code,
            "label": label,
            "tasks": [task for task in tasks if task.status == code],
            "prev_status": status_order[idx - 1] if idx > 0 else "",
            "next_status": status_order[idx + 1] if idx < len(status_order) - 1 else "",
        }
        for idx, (code, label) in enumerate(Task.Status.choices)
    ]

    task_form = TaskForm()
    task_form.fields["assigned_to"].queryset = team.members.all()
    return render(request, "challenges/team_detail.html", {
        "team": team,
        "memberships": team.memberships.select_related("user", "user__profile").all(),
        "tasks": tasks,
        "kanban_columns": kanban_columns,
        "messages_feed": team.messages.select_related("author").all(),
        "message_form": TeamMessageForm(),
        "task_form": task_form,
        "member_form": TeamMemberForm(),
        "is_member": is_member,
        "is_lead": is_lead,
    })


@login_required
@require_POST
def add_team_message(request, pk):
    team = get_object_or_404(Team, pk=pk)
    membership = _team_membership(team, request.user)
    if not _is_team_member(team, membership, request.user):
        return HttpResponseForbidden("Only team members can post messages.")
    form = TeamMessageForm(request.POST)
    if form.is_valid():
        message = form.save(commit=False)
        message.team, message.author = team, request.user
        message.save()
        messages.success(request, "Message posted to team room.")
    return redirect("team_detail", pk=team.pk)


@login_required
def team_updates(request, pk):
    """Return team chat messages as JSON so the room refreshes quietly without wiping drafts."""
    team = get_object_or_404(Team, pk=pk)
    items = [
        {
            "id": msg.pk,
            "author": msg.author.get_full_name() or msg.author.username,
            "created_at": msg.created_at.strftime("%b %d, %H:%M").replace(" 0", " "),
            "body": msg.body,
        }
        for msg in team.messages.select_related("author").all()
    ]
    return JsonResponse({"messages": items})


@login_required
@require_POST
def add_task(request, pk):
    team = get_object_or_404(Team, pk=pk)
    membership = _team_membership(team, request.user)
    if not _is_team_member(team, membership, request.user):
        return HttpResponseForbidden("Only team members can add tasks.")
    form = TaskForm(request.POST)
    form.fields["assigned_to"].queryset = team.members.all()
    if form.is_valid():
        task = form.save(commit=False)
        task.team = team
        task.save()
        messages.success(request, f"Task '{task.title}' added.")
    return redirect("team_detail", pk=team.pk)


@login_required
@require_POST
def move_task(request, pk, task_pk):
    """Update a Kanban task's status column; restricted to team members."""
    team = get_object_or_404(Team, pk=pk)
    membership = _team_membership(team, request.user)
    if not _is_team_member(team, membership, request.user):
        return HttpResponseForbidden("Only team members can move tasks.")
    task = get_object_or_404(Task, pk=task_pk, team=team)
    new_status = request.POST.get("status", "")
    if new_status not in Task.Status.values:
        return HttpResponseBadRequest("Invalid task status.")
    task.status = new_status
    task.save(update_fields=["status"])
    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or "application/json" in request.headers.get("Accept", ""):
        return JsonResponse({"ok": True, "task_id": task.pk, "status": task.status, "label": task.get_status_display()})
    messages.success(request, f"Moved '{task.title}' to {task.get_status_display()}.")
    return redirect("team_detail", pk=team.pk)


@login_required
@require_POST
def invite_team_member(request, pk):
    team = get_object_or_404(Team, pk=pk)
    membership = _team_membership(team, request.user)
    if not _is_team_lead(team, membership, request.user):
        return HttpResponseForbidden("Only team leads can invite or change members.")
    form = TeamMemberForm(request.POST)
    if form.is_valid():
        member_obj, _ = TeamMember.objects.update_or_create(
            team=team, user=form.cleaned_data["user"], defaults={"role": form.cleaned_data["role"]}
        )
        messages.success(request, f"Updated {member_obj.user.get_full_name() or member_obj.user.username} in team.")
    return redirect("team_detail", pk=team.pk)


@login_required
def mentor_list(request):
    mentors = MentorProfile.objects.select_related("user", "organization")
    my_requests = MentorRequest.objects.filter(student=request.user).select_related(
        "mentor__user", "mentor__organization", "challenge"
    )
    inbox_entries = []
    if hasattr(request.user, "mentor_profile"):
        inbox_queryset = request.user.mentor_profile.requests.select_related("student", "challenge")
        inbox_entries = [
            {"req": item, "form": MentorReplyForm(instance=item)}
            for item in inbox_queryset
        ]
    return render(request, "challenges/mentor_list.html", {
        "mentors": mentors,
        "my_requests": my_requests,
        "inbox_entries": inbox_entries,
        "is_mentor": hasattr(request.user, "mentor_profile"),
    })


@login_required
def request_mentor(request, pk):
    mentor = get_object_or_404(MentorProfile, pk=pk)
    form = MentorRequestForm(request.POST or None)
    form.fields["challenge"].queryset = Challenge.objects.filter(status__in=[Challenge.Status.OPEN, Challenge.Status.IN_PROGRESS])
    if request.method == "POST" and form.is_valid():
        mentor_request = form.save(commit=False)
        mentor_request.student, mentor_request.mentor = request.user, mentor
        mentor_request.save()
        messages.success(request, f"Mentorship request sent to {mentor}.")
        return redirect("mentor_list")
    return render(request, "challenges/form.html", {"form": form, "heading": f"Request mentorship from {mentor}", "submit_label": "Send request"})


@login_required
@require_POST
def respond_mentor_request(request, pk):
    """Allow a mentor to accept/complete a mentorship request, schedule a session, and give feedback."""
    mentor_request = get_object_or_404(MentorRequest.objects.select_related("mentor__user"), pk=pk)
    if mentor_request.mentor.user_id != request.user.id:
        return HttpResponseForbidden("Only the assigned mentor can respond to this request.")
    form = MentorReplyForm(request.POST, instance=mentor_request)
    if form.is_valid():
        form.save()
        messages.success(request, f"Saved response for {mentor_request.student.get_full_name() or mentor_request.student.username}.")
    else:
        messages.error(request, "Please check the session date/time and response fields.")
    return redirect("mentor_list")


@login_required
def profile_view(request):
    """Render and update the user's profile, skills/interests, points ring, and badges."""
    profile = profile_for(request.user)
    sync_badges_for_profile(profile)
    form = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        profile = form.save()
        sync_badges_for_profile(profile)
        messages.success(request, "Profile updated! Challenge recommendations refreshed.")
        return redirect("profile")
    earned_ids = set(request.user.achievements.values_list("badge_id", flat=True))
    return render(request, "challenges/profile.html", {
        "profile": profile,
        "form": form,
        "achievements": request.user.achievements.select_related("badge").order_by("badge__points_required"),
        "all_badges": Badge.objects.order_by("points_required"),
        "earned_badge_ids": earned_ids,
        "recommendations": _recommended_challenges(profile),
        **_points_ring_context(profile),
    })


def leaderboard(request):
    profiles = list(
        UserProfile.objects.select_related("user", "organization")
        .prefetch_related("user__achievements__badge")
        .order_by("-points", "user__username")[:12]
    )
    max_points = max((item.points for item in profiles), default=1) or 1
    for item in profiles:
        item.progress_percent = round(min(100, (item.points / max_points) * 100))
        item.earned_badges = sorted(
            (award.badge for award in item.user.achievements.all()),
            key=lambda badge: badge.points_required,
        )

    universities = list(
        Organization.objects.filter(organization_type=Organization.Type.UNIVERSITY).annotate(
            innovation_points=Sum("members__points", default=0), member_count=Count("members")
        ).order_by("-innovation_points", "name")
    )
    uni_max = max((uni.innovation_points for uni in universities), default=1) or 1
    for uni in universities:
        uni.progress_percent = round(min(100, (uni.innovation_points / uni_max) * 100)) if uni.innovation_points else 0

    return render(request, "challenges/leaderboard.html", {"profiles": profiles, "universities": universities})
