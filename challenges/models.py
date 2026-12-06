from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone


class Organization(models.Model):
    class Type(models.TextChoices):
        UNIVERSITY = "university", "University"
        INDUSTRY = "industry", "Industry"
        NGO = "ngo", "Non-profit / NGO"
        GOVERNMENT = "government", "Government"

    name = models.CharField(max_length=180, unique=True)
    organization_type = models.CharField(max_length=20, choices=Type.choices)
    website = models.URLField(blank=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class UserProfile(models.Model):
    class Role(models.TextChoices):
        STUDENT = "student", "Student"
        UNIVERSITY = "university", "University coordinator"
        ORGANIZATION = "organization", "Organisation partner"
        ADMINISTRATOR = "administrator", "Administrator"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.STUDENT)
    organization = models.ForeignKey(Organization, on_delete=models.SET_NULL, null=True, blank=True, related_name="members")
    bio = models.TextField(blank=True)
    skills = models.CharField(max_length=400, blank=True, help_text="Comma-separated skills")
    interests = models.CharField(max_length=400, blank=True, help_text="Comma-separated interests")
    preferred_technologies = models.CharField(max_length=400, blank=True)
    points = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} profile"


class Challenge(models.Model):
    class Category(models.TextChoices):
        EDUCATION = "education", "Education"
        ENVIRONMENT = "environment", "Environment"
        HEALTH = "health", "Healthcare"
        AGRICULTURE = "agriculture", "Agriculture"
        SMART_CITY = "smart_city", "Smart cities"
        TRANSPORTATION = "transportation", "Transportation"
        INCLUSION = "inclusion", "Inclusion"
        CIVIC = "civic", "Civic infrastructure"
        OTHER = "other", "Other"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        IN_PROGRESS = "in_progress", "In progress"
        CLOSED = "closed", "Closed"

    title = models.CharField(max_length=220)
    summary = models.CharField(max_length=300)
    description = models.TextField()
    category = models.CharField(max_length=20, choices=Category.choices)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.OPEN)
    location = models.CharField(max_length=120, blank=True)
    deadline = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="challenges")
    partner = models.ForeignKey(Organization, on_delete=models.SET_NULL, null=True, blank=True, related_name="challenges")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("challenge_detail", args=[self.pk])

    @property
    def deadline_info(self):
        """Return remaining-day label and urgency tone for the challenge deadline."""
        if not self.deadline:
            return None
        days_left = (self.deadline - timezone.localdate()).days
        if days_left < 0:
            return {"label": f"Closed {-days_left}d ago", "tone": "overdue", "days": days_left}
        if days_left == 0:
            return {"label": "Due today", "tone": "soon", "days": 0}
        if days_left <= 14:
            return {"label": f"{days_left}d left", "tone": "soon", "days": days_left}
        return {"label": f"{days_left}d left", "tone": "open", "days": days_left}


class Solution(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        SUBMITTED = "submitted", "Submitted"
        SELECTED = "selected", "Selected"

    class Stage(models.TextChoices):
        IDEA = "idea", "Idea submitted"
        REVIEW = "review", "Under review"
        APPROVED = "approved", "Approved"
        PROTOTYPE = "prototype", "Prototype development"
        TESTING = "testing", "Testing"
        IMPLEMENTED = "implemented", "Successfully implemented"

    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="solutions")
    title = models.CharField(max_length=220)
    proposal = models.TextField()
    team_name = models.CharField(max_length=120)
    team = models.ForeignKey("Team", on_delete=models.SET_NULL, null=True, blank=True, related_name="solutions")
    submitted_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="solutions")
    collaborating_organization = models.ForeignKey(Organization, on_delete=models.SET_NULL, null=True, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    stage = models.CharField(max_length=20, choices=Stage.choices, default=Stage.IDEA)
    progress = models.PositiveSmallIntegerField(default=0, validators=[MinValueValidator(0), MaxValueValidator(100)])
    document = models.FileField(upload_to="solution_documents/", blank=True)
    github_url = models.URLField(blank=True)
    prototype_url = models.URLField(blank=True)
    submitted_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-submitted_at"]

    def __str__(self):
        return self.title


class Team(models.Model):
    name = models.CharField(max_length=120, unique=True)
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="teams")
    description = models.TextField(blank=True)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="owned_teams")
    members = models.ManyToManyField(settings.AUTH_USER_MODEL, through="TeamMember", related_name="teams")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class TeamMember(models.Model):
    class Role(models.TextChoices):
        LEAD = "lead", "Team lead"
        CONTRIBUTOR = "contributor", "Contributor"
        MENTOR = "mentor", "Mentor"

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="memberships")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_memberships")
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.CONTRIBUTOR)
    joined_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["team", "user"], name="unique_team_member")]

    def __str__(self):
        return f"{self.user} · {self.team}"


class Task(models.Model):
    class Status(models.TextChoices):
        TODO = "todo", "To do"
        IN_PROGRESS = "in_progress", "In progress"
        REVIEW = "review", "In review"
        DONE = "done", "Done"

    class Priority(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="tasks")
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="assigned_tasks")
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.TODO)
    priority = models.CharField(max_length=10, choices=Priority.choices, default=Priority.MEDIUM)
    due_date = models.DateField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["due_date", "created_at"]

    def __str__(self):
        return self.title


class ChallengeComment(models.Model):
    challenge = models.ForeignKey(Challenge, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="challenge_comments")
    body = models.TextField()
    is_mentor_feedback = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class TeamMessage(models.Model):
    team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name="messages")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="team_messages")
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]


class MentorProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mentor_profile")
    organization = models.ForeignKey(Organization, on_delete=models.SET_NULL, null=True, blank=True, related_name="mentors")
    expertise = models.CharField(max_length=300)
    bio = models.TextField()
    available_hours_per_month = models.PositiveSmallIntegerField(default=4)

    def __str__(self):
        return self.user.get_full_name() or self.user.username


class MentorRequest(models.Model):
    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        ACCEPTED = "accepted", "Accepted"
        COMPLETED = "completed", "Completed"

    student = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="mentor_requests")
    mentor = models.ForeignKey(MentorProfile, on_delete=models.CASCADE, related_name="requests")
    challenge = models.ForeignKey(Challenge, on_delete=models.SET_NULL, null=True, blank=True, related_name="mentor_requests")
    note = models.TextField()
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    feedback = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]


class Badge(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=220)
    icon = models.CharField(max_length=10, default="✦")
    points_required = models.PositiveIntegerField(default=0)

    def __str__(self):
        return self.name


class Achievement(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="achievements")
    badge = models.ForeignKey(Badge, on_delete=models.CASCADE, related_name="awards")
    awarded_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "badge"], name="unique_user_badge")]
