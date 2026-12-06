from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Achievement, Badge, Challenge, MentorProfile, MentorRequest, Organization, Solution, Task, Team, TeamMember


class ChallengePlatformTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user("collaborator", password="safe-password")
        self.organization = Organization.objects.create(
            name="City Innovation Lab", organization_type=Organization.Type.GOVERNMENT
        )
        self.challenge = Challenge.objects.create(
            title="Reduce food waste in campus canteens",
            summary="Create a measurable approach that prevents edible food from being discarded.",
            description="Teams should propose a pilot that can be tested with one university canteen.",
            category=Challenge.Category.ENVIRONMENT,
            created_by=self.user,
            partner=self.organization,
        )

    def test_challenge_list_displays_a_challenge(self):
        response = self.client.get(reverse("challenge_list"))
        self.assertContains(response, self.challenge.title)

    def test_challenge_list_can_be_searched(self):
        response = self.client.get(reverse("challenge_list"), {"q": "food waste"})
        self.assertContains(response, self.challenge.title)

    def test_authenticated_user_can_submit_solution(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("submit_solution", args=[self.challenge.pk]), {
            "title": "Smart portion planning",
            "team_name": "Campus Circularity Team",
            "proposal": "Measure demand, offer pre-orders, and redistribute safe surplus.",
            "collaborating_organization": self.organization.pk,
        })
        self.assertRedirects(response, self.challenge.get_absolute_url())
        solution = Solution.objects.get(title="Smart portion planning")
        self.assertEqual(solution.status, Solution.Status.SUBMITTED)

    def test_dashboard_shows_role_aware_metrics(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, "Student dashboard")
        self.assertContains(response, "Total challenges")

    def test_root_opens_separate_login_page_first_for_visitors(self):
        response = self.client.get(reverse("home"))
        self.assertRedirects(response, reverse("login"))

    def test_root_redirects_authenticated_user_to_challenges(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("home"))
        self.assertRedirects(response, reverse("challenge_list"))

    def test_login_page_is_standalone_and_interactive(self):
        response = self.client.get(reverse("login"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Explore your workspace by role")
        self.assertContains(response, "Keep me signed in")
        self.assertContains(response, reverse("register"))
        self.assertNotContains(response, reverse("leaderboard"))

    def test_user_can_sign_in_and_redirect_to_next(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "collaborator",
                "password": "safe-password",
                "next": reverse("dashboard"),
            },
        )
        self.assertRedirects(response, reverse("dashboard"))

    def test_user_sign_in_without_next_opens_challenges(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "collaborator",
                "password": "safe-password",
            },
        )
        self.assertRedirects(response, reverse("challenge_list"))

    def test_invalid_login_shows_error_without_redirect(self):
        response = self.client.post(
            reverse("login"),
            {
                "username": "collaborator",
                "password": "wrong-password",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Could not sign you in.")

    def test_user_can_register_on_separate_register_page(self):
        get_response = self.client.get(reverse("register"))
        self.assertEqual(get_response.status_code, 200)
        self.assertContains(get_response, reverse("login"))
        response = self.client.post(
            reverse("register"),
            {
                "username": "new_partner",
                "first_name": "Riya",
                "last_name": "Sen",
                "email": "riya@example.test",
                "role": "organization",
                "skills": "urban mobility",
                "password1": "StrongPass2026!",
                "password2": "StrongPass2026!",
            },
        )
        self.assertRedirects(response, reverse("challenge_list"))
        created_user = get_user_model().objects.get(username="new_partner")
        self.assertEqual(created_user.profile.role, "organization")
        self.assertEqual(created_user.profile.skills, "urban mobility")

    def test_protected_route_redirects_to_custom_login(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('dashboard')}")

    def test_authenticated_workspace_renders_left_sidebar_tabs(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard"))
        self.assertContains(response, 'class="sidebar"')
        for label in ["Discover", "Leaderboard", "Teams", "Mentors", "Dashboard", "Profile", "Post a challenge", "Sign out"]:
            self.assertContains(response, label)
        self.assertContains(response, 'class="side-link is-active" href="/dashboard/"')

    def test_team_permissions_enforce_member_and_lead_roles(self):
        outsider = get_user_model().objects.create_user("outsider", password="StrongPassword9!")
        contributor = get_user_model().objects.create_user("member_user", password="StrongPassword9!")
        team = Team.objects.create(name="Zero Waste Pilots", challenge=self.challenge, owner=self.user)
        TeamMember.objects.create(team=team, user=self.user, role=TeamMember.Role.LEAD)
        TeamMember.objects.create(team=team, user=contributor, role=TeamMember.Role.CONTRIBUTOR)
        task = Task.objects.create(team=team, title="Unassigned check", assigned_to=None)

        # Outsider gets read-only view (and unassigned task does not crash)
        self.client.force_login(outsider)
        detail = self.client.get(reverse("team_detail", args=[team.pk]))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, "Read-only view")
        self.assertContains(detail, "Unassigned")
        self.assertNotContains(detail, "window.location.reload")

        # Outsider blocked from posting, adding tasks, moving tasks, or inviting
        self.assertEqual(self.client.post(reverse("add_team_message", args=[team.pk]), {"body": "Hi"}).status_code, 403)
        self.assertEqual(self.client.post(reverse("add_task", args=[team.pk]), {"title": "Hack"}).status_code, 403)
        self.assertEqual(self.client.post(reverse("move_task", args=[team.pk, task.pk]), {"status": "done"}).status_code, 403)
        self.assertEqual(
            self.client.post(reverse("invite_team_member", args=[team.pk]), {"user": outsider.pk, "role": "lead"}).status_code,
            403,
        )

        # Non-lead member can post, add/move tasks, but cannot invite
        self.client.force_login(contributor)
        self.assertEqual(self.client.post(reverse("add_team_message", args=[team.pk]), {"body": "On it!"}).status_code, 302)
        move_resp = self.client.post(
            reverse("move_task", args=[team.pk, task.pk]),
            {"status": "review"},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(move_resp.status_code, 200)
        task.refresh_from_db()
        self.assertEqual(task.status, Task.Status.REVIEW)
        self.assertEqual(
            self.client.post(reverse("invite_team_member", args=[team.pk]), {"user": outsider.pk, "role": "lead"}).status_code,
            403,
        )

        # Quiet JSON updates endpoint returns messages
        updates = self.client.get(reverse("team_updates", args=[team.pk]))
        self.assertEqual(updates.status_code, 200)
        self.assertContains(updates, "On it!")

        # Lead can invite
        self.client.force_login(self.user)
        invite = self.client.post(reverse("invite_team_member", args=[team.pk]), {"user": outsider.pk, "role": "contributor"})
        self.assertRedirects(invite, reverse("team_detail", args=[team.pk]))
        self.assertTrue(TeamMember.objects.filter(team=team, user=outsider, role="contributor").exists())

    def test_points_awarded_once_per_challenge_and_badges_auto_awarded(self):
        badge = Badge.objects.create(name="First Spark", description="First submission", icon="✦", points_required=75)
        self.client.force_login(self.user)
        payload = {
            "title": "First solution",
            "team_name": "Team One",
            "proposal": "Initial proposal.",
            "collaborating_organization": self.organization.pk,
        }
        self.client.post(reverse("submit_solution", args=[self.challenge.pk]), payload)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.points, 75)
        self.assertTrue(Achievement.objects.filter(user=self.user, badge=badge).exists())

        # Repeat submission on the same challenge grants no extra points
        payload["title"] = "Second solution"
        self.client.post(reverse("submit_solution", args=[self.challenge.pk]), payload)
        self.user.profile.refresh_from_db()
        self.assertEqual(self.user.profile.points, 75)

    def test_weak_passwords_are_rejected_on_register(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "weak_user",
                "first_name": "Test",
                "last_name": "User",
                "email": "weak@example.test",
                "role": "student",
                "password1": "1",
                "password2": "1",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(get_user_model().objects.filter(username="weak_user").exists())

    def test_mentor_inbox_reply_and_student_visibility(self):
        mentor_user = get_user_model().objects.create_user("mentor_alice", password="StrongPassword9!")
        mentor = MentorProfile.objects.create(user=mentor_user, expertise="Circular design", bio="Experienced mentor.")
        req = MentorRequest.objects.create(student=self.user, mentor=mentor, challenge=self.challenge, note="Need pilot advice.")

        # Non-mentor cannot respond
        self.client.force_login(self.user)
        self.assertEqual(
            self.client.post(reverse("respond_mentor_request", args=[req.pk]), {"status": "accepted"}).status_code,
            403,
        )

        # Mentor accepts, schedules session, and writes feedback
        self.client.force_login(mentor_user)
        inbox = self.client.get(reverse("mentor_list"))
        self.assertContains(inbox, "Incoming mentorship requests")
        resp = self.client.post(
            reverse("respond_mentor_request", args=[req.pk]),
            {"status": "accepted", "scheduled_at": "2026-12-20T14:30", "feedback": "Let's review your prototype metrics."},
        )
        self.assertRedirects(resp, reverse("mentor_list"))
        req.refresh_from_db()
        self.assertEqual(req.status, MentorRequest.Status.ACCEPTED)
        self.assertIn("prototype metrics", req.feedback)

        # Student sees reply on Mentors page
        self.client.force_login(self.user)
        student_view = self.client.get(reverse("mentor_list"))
        self.assertContains(student_view, "Let&#x27;s review your prototype metrics.")
        self.assertContains(student_view, "Session scheduled")

    def test_profile_edit_updates_recommendations_and_shows_badges(self):
        Badge.objects.create(name="Starter", description="Welcome", icon="✦", points_required=0)
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse("profile"),
            {
                "first_name": "Maya",
                "last_name": "Rao",
                "skills": "food waste, composting",
                "interests": "environment",
                "bio": "Researcher",
            },
            follow=True,
        )
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Profile updated!")
        self.assertContains(resp, "Starter")
        self.assertContains(resp, self.challenge.title)

    def test_deadline_chip_leaderboard_badges_and_welcome_page(self):
        self.challenge.deadline = timezone.localdate() + timedelta(days=5)
        self.challenge.save(update_fields=["deadline"])
        Badge.objects.create(name="Pioneer", description="Earned 50 pts", icon="⚑", points_required=50)
        self.user.profile.points = 100
        self.user.profile.save()

        self.client.force_login(self.user)
        detail = self.client.get(reverse("challenge_detail", args=[self.challenge.pk]))
        self.assertContains(detail, "5d left")

        lb = self.client.get(reverse("leaderboard"))
        self.assertContains(lb, "leader-bar")
        self.assertContains(lb, "⚑")

        welcome = self.client.get(reverse("welcome"))
        self.assertEqual(welcome.status_code, 200)
        self.assertContains(welcome, "welcome-particles")
        self.assertContains(welcome, self.organization.name)
