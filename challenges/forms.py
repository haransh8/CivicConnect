from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from .models import Challenge, ChallengeComment, MentorRequest, Solution, Task, Team, TeamMember, TeamMessage, UserProfile


class SignInForm(AuthenticationForm):
    """Authentication form with placeholders, autocomplete hints, and session persistence toggle."""

    remember_me = forms.BooleanField(
        required=False,
        initial=True,
        label="Keep me signed in for 14 days",
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({
            "placeholder": "e.g. dev_student",
            "autocomplete": "username",
            "autofocus": True,
        })
        self.fields["password"].widget.attrs.update({
            "placeholder": "Enter your password",
            "autocomplete": "current-password",
        })


class SignUpForm(UserCreationForm):
    """Registration form that provisions a User and configures their CivicConnect profile."""

    SIGNUP_ROLE_CHOICES = [
        (UserProfile.Role.STUDENT, "Student"),
        (UserProfile.Role.UNIVERSITY, "University coordinator"),
        (UserProfile.Role.ORGANIZATION, "Organisation partner"),
    ]

    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "First name", "autocomplete": "given-name"}),
    )
    last_name = forms.CharField(
        max_length=150,
        required=False,
        widget=forms.TextInput(attrs={"placeholder": "Last name", "autocomplete": "family-name"}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"placeholder": "you@university.edu", "autocomplete": "email"}),
    )
    role = forms.ChoiceField(choices=SIGNUP_ROLE_CHOICES, initial=UserProfile.Role.STUDENT)
    skills = forms.CharField(
        max_length=400,
        required=False,
        label="Skills or focus areas (optional)",
        widget=forms.TextInput(attrs={"placeholder": "e.g. Python, UX research, public health"}),
    )

    class Meta(UserCreationForm.Meta):
        model = get_user_model()
        fields = ["username", "first_name", "last_name", "email", "role", "skills", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.update({
            "placeholder": "Choose a username",
            "autocomplete": "username",
        })
        self.fields["password1"].widget.attrs.update({
            "placeholder": "Create a strong password",
            "autocomplete": "new-password",
        })
        self.fields["password2"].widget.attrs.update({
            "placeholder": "Confirm your password",
            "autocomplete": "new-password",
        })

    def save(self, commit=True):
        user = super().save(commit=commit)
        if commit:
            UserProfile.objects.update_or_create(
                user=user,
                defaults={
                    "role": self.cleaned_data["role"],
                    "skills": self.cleaned_data.get("skills", "").strip(),
                },
            )
        return user


class ChallengeForm(forms.ModelForm):
    class Meta:
        model = Challenge
        fields = ["title", "summary", "description", "category", "location", "deadline", "partner"]
        widgets = {"deadline": forms.DateInput(attrs={"type": "date"})}


class SolutionForm(forms.ModelForm):
    class Meta:
        model = Solution
        fields = ["title", "team_name", "team", "proposal", "collaborating_organization", "document", "github_url", "prototype_url"]


class TeamForm(forms.ModelForm):
    class Meta:
        model = Team
        fields = ["name", "challenge", "description"]


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ["title", "description", "assigned_to", "status", "priority", "due_date"]
        widgets = {"due_date": forms.DateInput(attrs={"type": "date"})}


class CommentForm(forms.ModelForm):
    class Meta:
        model = ChallengeComment
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 3, "placeholder": "Share an insight, question, or resource…"})}


class TeamMessageForm(forms.ModelForm):
    class Meta:
        model = TeamMessage
        fields = ["body"]
        widgets = {"body": forms.Textarea(attrs={"rows": 2, "placeholder": "Write to the project room…"})}


class TeamMemberForm(forms.ModelForm):
    class Meta:
        model = TeamMember
        fields = ["user", "role"]


class MentorRequestForm(forms.ModelForm):
    class Meta:
        model = MentorRequest
        fields = ["challenge", "note"]
        widgets = {"note": forms.Textarea(attrs={"rows": 4, "placeholder": "What would you like help with?"})}


class MentorReplyForm(forms.ModelForm):
    """Form for mentors to accept/complete a mentorship request, schedule a session, and give feedback."""

    class Meta:
        model = MentorRequest
        fields = ["status", "scheduled_at", "feedback"]
        widgets = {
            "scheduled_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "feedback": forms.Textarea(attrs={"rows": 3, "placeholder": "Share session notes, guidance, or next steps…"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["scheduled_at"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M"]


class ProfileForm(forms.ModelForm):
    """Form allowing users to edit their display name, bio, skills, interests, and organization."""

    first_name = forms.CharField(max_length=150, required=False)
    last_name = forms.CharField(max_length=150, required=False)

    class Meta:
        model = UserProfile
        fields = ["organization", "bio", "skills", "interests", "preferred_technologies"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3, "placeholder": "Briefly describe your background and goals…"}),
            "skills": forms.TextInput(attrs={"placeholder": "e.g. Python, UX research, public health"}),
            "interests": forms.TextInput(attrs={"placeholder": "e.g. climate, education, smart cities"}),
            "preferred_technologies": forms.TextInput(attrs={"placeholder": "e.g. Django, React, IoT"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.user_id:
            self.fields["first_name"].initial = self.instance.user.first_name
            self.fields["last_name"].initial = self.instance.user.last_name

    def save(self, commit=True):
        profile = super().save(commit=commit)
        user = profile.user
        user.first_name = self.cleaned_data.get("first_name", "").strip()
        user.last_name = self.cleaned_data.get("last_name", "").strip()
        if commit:
            user.save(update_fields=["first_name", "last_name"])
        return profile
