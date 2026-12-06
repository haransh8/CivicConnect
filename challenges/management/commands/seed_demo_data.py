"""Create safe, synthetic data for a lively local CivicConnect demonstration."""
from datetime import date

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from challenges.models import (Achievement, Badge, Challenge, ChallengeComment,
                               MentorProfile, MentorRequest, Organization, Solution,
                               Task, Team, TeamMember, TeamMessage, UserProfile)


class Command(BaseCommand):
    help = "Create or update a synthetic CivicConnect demonstration dataset."

    def handle(self, *args, **options):
        user_model = get_user_model()
        people = [
            ("demo_admin", "Aarav", "Shah", True),
            ("maya_research", "Maya", "Rao", False),
            ("dev_student", "Dev", "Kumar", False),
            ("leena_partner", "Leena", "Nair", False),
            ("farhan_maker", "Farhan", "Ali", False),
            ("noor_mentor", "Noor", "Menon", False),
            ("isha_mentor", "Isha", "Kapoor", False),
        ]
        users = {}
        for username, first_name, last_name, is_staff in people:
            user, _ = user_model.objects.get_or_create(username=username)
            user.first_name = first_name
            user.last_name = last_name
            user.email = f"{username}@example.test"
            user.is_staff = is_staff
            user.is_superuser = is_staff
            user.set_password("CivicConnect2026!")
            user.save()
            users[username] = user

        organizations = [
            ("Bengaluru Urban Innovation Lab", Organization.Type.GOVERNMENT, "A civic laboratory working on people-first city services."),
            ("Sahyadri Institute of Technology", Organization.Type.UNIVERSITY, "An interdisciplinary university committed to applied public-interest research."),
            ("GreenLoop Materials", Organization.Type.INDUSTRY, "A circular-economy company partnering on practical waste reduction."),
            ("Healthy Neighbourhoods Collective", Organization.Type.NGO, "A community organisation improving access to preventive health."),
            ("AquaSense Labs", Organization.Type.INDUSTRY, "Water systems specialists building low-cost sensing and monitoring tools."),
            ("National Design University", Organization.Type.UNIVERSITY, "Design researchers and students working with local communities."),
            ("Access India Network", Organization.Type.NGO, "An advocacy network for inclusive, accessible public spaces."),
        ]
        orgs = {}
        for name, organization_type, description in organizations:
            org, _ = Organization.objects.update_or_create(
                name=name,
                defaults={"organization_type": organization_type, "description": description},
            )
            orgs[name] = org

        profiles = {
            "demo_admin": (UserProfile.Role.ADMINISTRATOR, None, "Platform administrator", "strategy, impact measurement", "social impact, partnerships", "Python, Django", 980),
            "maya_research": (UserProfile.Role.STUDENT, "Sahyadri Institute of Technology", "Public-interest researcher and systems thinker.", "research, UX, public health, Python", "healthcare, education", "Python, data analysis", 760),
            "dev_student": (UserProfile.Role.STUDENT, "National Design University", "Design student who prototypes civic technology.", "design thinking, prototyping, JavaScript", "smart cities, mobility", "Figma, React, Python", 845),
            "leena_partner": (UserProfile.Role.ORGANIZATION, "Bengaluru Urban Innovation Lab", "Innovation partner for practical urban pilots.", "policy, community engagement, service design", "smart cities, transportation", "data dashboards", 690),
            "farhan_maker": (UserProfile.Role.STUDENT, "GreenLoop Materials", "Maker focused on circular material systems.", "circular economy, hardware, facilitation", "environment, agriculture", "IoT, Python", 725),
            "noor_mentor": (UserProfile.Role.ORGANIZATION, "AquaSense Labs", "Water systems engineer and impact mentor.", "IoT, water systems, product strategy", "environment, agriculture", "Python, embedded systems", 890),
            "isha_mentor": (UserProfile.Role.ORGANIZATION, "Healthy Neighbourhoods Collective", "Inclusive-service designer and mentor.", "accessibility, service design, health", "healthcare, inclusion", "UX research", 810),
        }
        for username, (role, org_name, bio, skills, interests, tech, points) in profiles.items():
            UserProfile.objects.update_or_create(
                user=users[username], defaults={"role": role, "organization": orgs.get(org_name), "bio": bio,
                "skills": skills, "interests": interests, "preferred_technologies": tech, "points": points},
            )

        challenges = [
            {
                "title": "Cooler bus stops for heat-safe commutes",
                "summary": "Design an affordable heat-relief upgrade for high-footfall bus stops before next summer.",
                "description": "Daily commuters regularly wait 15–25 minutes in direct sun. We need a modular pilot that combines shade, ventilation, drinking-water access, and clear wayfinding without blocking pedestrian movement.",
                "category": Challenge.Category.CIVIC, "status": Challenge.Status.OPEN, "location": "Bengaluru", "deadline": date(2027, 2, 15),
                "partner": "Bengaluru Urban Innovation Lab", "owner": "leena_partner",
            },
            {
                "title": "Make campus food waste visible—and preventable",
                "summary": "Create a measurement and behaviour-change pilot for three busy university canteens.",
                "description": "The university wants a student-friendly way to measure plate waste, forecast demand, and redirect safe surplus to community partners. The solution should be privacy-respecting and simple for canteen staff to operate.",
                "category": Challenge.Category.ENVIRONMENT, "status": Challenge.Status.IN_PROGRESS, "location": "Mysuru", "deadline": date(2027, 1, 20),
                "partner": "Sahyadri Institute of Technology", "owner": "maya_research",
            },
            {
                "title": "A refill network for neighbourhood essentials",
                "summary": "Help residents replace single-use packaging with an easy, trusted refill routine.",
                "description": "Local shops want to trial refill stations for household staples but need clear customer incentives, hygiene protocols, container tracking, and a light-touch digital experience.",
                "category": Challenge.Category.ENVIRONMENT, "status": Challenge.Status.OPEN, "location": "Pune", "deadline": date(2027, 3, 10),
                "partner": "GreenLoop Materials", "owner": "farhan_maker",
            },
            {
                "title": "Earlier support for adolescent mental wellbeing",
                "summary": "Co-design a low-stigma route from school concerns to trusted support.",
                "description": "Teachers notice warning signs but lack an appropriate referral workflow. The pilot should offer young people private, culturally relevant self-guidance and make escalation to qualified support clear and safe.",
                "category": Challenge.Category.HEALTH, "status": Challenge.Status.OPEN, "location": "Hyderabad", "deadline": date(2027, 2, 28),
                "partner": "Healthy Neighbourhoods Collective", "owner": "maya_research",
            },
            {
                "title": "Detect water leaks before they become shortages",
                "summary": "Build a low-maintenance monitoring system for leaks in public-school water networks.",
                "description": "Facilities teams currently discover leaks after major water loss. We are seeking a sensor, process, or analytics approach that can work with intermittent connectivity and limited maintenance capacity.",
                "category": Challenge.Category.CIVIC, "status": Challenge.Status.IN_PROGRESS, "location": "Chennai", "deadline": date(2027, 1, 31),
                "partner": "AquaSense Labs", "owner": "dev_student",
            },
            {
                "title": "Wayfinding that works for everyone",
                "summary": "Reimagine navigation in a busy public hospital for visitors with varied access needs.",
                "description": "Visitors report getting lost and missing appointments. Teams should explore multilingual, tactile, visual, and digital wayfinding elements that serve people with disabilities, low literacy, and first-time visitors.",
                "category": Challenge.Category.INCLUSION, "status": Challenge.Status.OPEN, "location": "Kochi", "deadline": date(2027, 3, 25),
                "partner": "Access India Network", "owner": "leena_partner",
            },
            {
                "title": "Neighbourhood learning spaces after school",
                "summary": "Activate underused community rooms for joyful, accessible learning sessions.",
                "description": "Families have identified a lack of safe, affordable places for children to learn and create after school. Proposals should blend local mentors, low-cost materials, and a sustainable operating model.",
                "category": Challenge.Category.EDUCATION, "status": Challenge.Status.OPEN, "location": "Jaipur", "deadline": date(2027, 2, 8),
                "partner": "National Design University", "owner": "dev_student",
            },
            {
                "title": "Accessible first-mile journeys to metro stations",
                "summary": "Prototype inclusive ways for older adults and disabled residents to reach the metro safely.",
                "description": "The last 800 metres can be the hardest part of a metro trip. Explore a community-backed solution spanning street conditions, pick-up points, service coordination, and trustworthy journey information.",
                "category": Challenge.Category.INCLUSION, "status": Challenge.Status.CLOSED, "location": "Delhi", "deadline": date(2026, 12, 15),
                "partner": "Access India Network", "owner": "farhan_maker",
            },
            {
                "title": "Turn rooftop rain into a campus resilience resource",
                "summary": "Develop a shared plan to capture, monitor, and reuse rainwater across a university precinct.",
                "description": "The campus has large roofs and seasonal water stress. The partner needs a phased plan covering capture potential, water quality, student engagement, and a dashboard for facilities teams.",
                "category": Challenge.Category.ENVIRONMENT, "status": Challenge.Status.OPEN, "location": "Coimbatore", "deadline": date(2027, 4, 5),
                "partner": "Sahyadri Institute of Technology", "owner": "maya_research",
            },
            {
                "title": "Local language help for digital public services",
                "summary": "Make essential online services easier to complete for first-time digital users.",
                "description": "Residents say online forms are hard to understand and support is inconsistent. Create an assisted digital experience that uses plain language, local language prompts, and transparent progress updates.",
                "category": Challenge.Category.CIVIC, "status": Challenge.Status.OPEN, "location": "Lucknow", "deadline": date(2027, 3, 1),
                "partner": "Bengaluru Urban Innovation Lab", "owner": "leena_partner",
            },
            {
                "title": "Smarter market links for smallholder farmers",
                "summary": "Help growers make timely crop, weather, and local-market decisions with information they trust.",
                "description": "Farmers need a low-data, local-language service that combines crop advice, weather alerts, and transparent market price signals. Design for shared phones and community support workers.",
                "category": Challenge.Category.AGRICULTURE, "status": Challenge.Status.OPEN, "location": "Nashik", "deadline": date(2027, 3, 18),
                "partner": "AquaSense Labs", "owner": "noor_mentor",
            },
            {
                "title": "A neighbourhood dashboard for safer streets",
                "summary": "Turn resident observations into prioritised, action-ready public-space improvements.",
                "description": "Residents report unsafe crossings, broken lighting, and inaccessible pavements, but reports disappear into separate systems. Build a transparent civic dashboard that helps neighbourhood groups and agencies act together.",
                "category": Challenge.Category.SMART_CITY, "status": Challenge.Status.OPEN, "location": "Bengaluru", "deadline": date(2027, 4, 14),
                "partner": "Bengaluru Urban Innovation Lab", "owner": "leena_partner",
            },
            {
                "title": "Last-mile mobility for shift workers",
                "summary": "Prototype safer, more predictable shared travel for workers commuting outside peak hours.",
                "description": "Workers on late and early shifts often face expensive or unsafe last-mile trips. We need a practical pilot that brings together route data, reliable pickup points, and employer or neighbourhood partnerships.",
                "category": Challenge.Category.TRANSPORTATION, "status": Challenge.Status.OPEN, "location": "Hyderabad", "deadline": date(2027, 3, 30),
                "partner": "Healthy Neighbourhoods Collective", "owner": "isha_mentor",
            },
        ]
        challenge_map = {}
        for item in challenges:
            challenge, _ = Challenge.objects.update_or_create(
                title=item["title"],
                defaults={
                    "summary": item["summary"], "description": item["description"], "category": item["category"],
                    "status": item["status"], "location": item["location"], "deadline": item["deadline"],
                    "partner": orgs[item["partner"]], "created_by": users[item["owner"]],
                },
            )
            challenge_map[item["title"]] = challenge

        solutions = [
            ("Cooler bus stops for heat-safe commutes", "ShadeShare Transit Kit", "Civic Climbers", "A kit of reflective shade sails, mist-free airflow fins, water refill maps, and heat alert signs that can be installed in a single overnight shift.", "selected", "dev_student", "National Design University"),
            ("Cooler bus stops for heat-safe commutes", "WaitWise", "Transit Futures", "A community reporting map that prioritises stops for upgrades using real waiting-time and heat-exposure observations.", "submitted", "farhan_maker", "Sahyadri Institute of Technology"),
            ("Make campus food waste visible—and preventable", "Plate to Plan", "Circular Campus", "A smart scale workflow paired with meal-preference polling and a daily staff dashboard that makes waste patterns visible before service begins.", "selected", "dev_student", "GreenLoop Materials"),
            ("Make campus food waste visible—and preventable", "Second Serving Network", "The Leftovers Lab", "A QR-coded surplus handoff process linking verified canteens to nearby community kitchens.", "submitted", "maya_research", "Healthy Neighbourhoods Collective"),
            ("A refill network for neighbourhood essentials", "Refill Passport", "Less Plastic Collective", "A deposit-light container pass and neighbourhood reward system that works at participating local stores.", "submitted", "farhan_maker", "GreenLoop Materials"),
            ("Earlier support for adolescent mental wellbeing", "Pause & Talk", "PeerCare Studio", "A co-designed peer listener programme with private self-check-ins and clear clinician-approved escalation paths.", "submitted", "maya_research", "Healthy Neighbourhoods Collective"),
            ("Detect water leaks before they become shortages", "DropSignal", "Water Watchers", "Low-power acoustic sensors with a simple SMS exception report for facilities staff.", "selected", "dev_student", "AquaSense Labs"),
            ("Wayfinding that works for everyone", "Follow the Blue Line", "Inclusive Routes", "A colour, icon, tactile, and local-language route system tested with visitors who have varied mobility and vision needs.", "submitted", "leena_partner", "National Design University"),
            ("Neighbourhood learning spaces after school", "Maker Hours", "Open Door Educators", "A reusable toolkit for local mentors to host weekly project-based learning sessions in community rooms.", "submitted", "maya_research", "National Design University"),
            ("Accessible first-mile journeys to metro stations", "MetroMitra", "Step-Free City", "A trusted volunteer-assisted booking pilot paired with accessibility reports for key walking routes.", "selected", "farhan_maker", "Access India Network"),
            ("Turn rooftop rain into a campus resilience resource", "Rain Commons", "Blue Roof Collective", "A staged harvesting plan with student-led water quality monitoring and a public display of stored water.", "submitted", "dev_student", "AquaSense Labs"),
            ("Local language help for digital public services", "Form Friend", "PlainSpeak Lab", "A guided form companion that explains government-service steps in plain English, Hindi, and Kannada.", "submitted", "leena_partner", "Bengaluru Urban Innovation Lab"),
            ("Smarter market links for smallholder farmers", "FarmSignal", "Harvest Links", "A voice-first crop and market briefing service delivered through trusted farmer producer groups.", "submitted", "farhan_maker", "AquaSense Labs"),
            ("A neighbourhood dashboard for safer streets", "Street Signals", "Neighbourhood Data Lab", "A simple evidence map that clusters civic reports and shows the status of each requested improvement.", "submitted", "dev_student", "Bengaluru Urban Innovation Lab"),
            ("Last-mile mobility for shift workers", "ShiftRide Circles", "Safe Arrival", "A shared pickup-circle pilot that combines verified drivers, workplace cohorts, and dependable travel updates.", "submitted", "maya_research", "Healthy Neighbourhoods Collective"),
        ]
        stage_by_status = {
            "selected": (Solution.Stage.PROTOTYPE, 65),
            "submitted": (Solution.Stage.REVIEW, 20),
        }
        for challenge_title, title, team_name, proposal, status, username, org_name in solutions:
            stage, progress = stage_by_status[status]
            Solution.objects.update_or_create(
                challenge=challenge_map[challenge_title], title=title,
                defaults={"team_name": team_name, "proposal": proposal, "status": status,
                          "submitted_by": users[username], "collaborating_organization": orgs[org_name],
                          "stage": stage, "progress": progress,
                          "github_url": f"https://github.com/civicconnect-demo/{title.lower().replace(' ', '-')}",
                          "prototype_url": f"https://demo.example.test/{title.lower().replace(' ', '-')}/"},
            )

        team_data = [
            ("Civic Climbers", "Cooler bus stops for heat-safe commutes", "A design-and-data team prototyping heat-safe bus stop upgrades.", "dev_student", [("dev_student", "lead"), ("maya_research", "contributor"), ("noor_mentor", "mentor")], "ShadeShare Transit Kit"),
            ("Circular Campus", "Make campus food waste visible—and preventable", "Students and food systems partners reducing avoidable canteen waste.", "maya_research", [("maya_research", "lead"), ("farhan_maker", "contributor"), ("isha_mentor", "mentor")], "Plate to Plan"),
            ("Water Watchers", "Detect water leaks before they become shortages", "A practical sensing team for resilient school water systems.", "dev_student", [("dev_student", "lead"), ("farhan_maker", "contributor"), ("noor_mentor", "mentor")], "DropSignal"),
            ("Step-Free City", "Accessible first-mile journeys to metro stations", "An accessibility-led group making metro journeys easier to start.", "farhan_maker", [("farhan_maker", "lead"), ("leena_partner", "contributor"), ("isha_mentor", "mentor")], "MetroMitra"),
        ]
        teams = {}
        for name, challenge_title, description, owner, members, solution_title in team_data:
            team, _ = Team.objects.update_or_create(
                name=name, defaults={"challenge": challenge_map[challenge_title], "description": description, "owner": users[owner]},
            )
            teams[name] = team
            for username, role in members:
                TeamMember.objects.update_or_create(team=team, user=users[username], defaults={"role": role})
            Solution.objects.filter(challenge=challenge_map[challenge_title], title=solution_title).update(team=team)

        tasks = [
            ("Civic Climbers", "Map peak heat exposure", "Validate the highest-priority stops using commuter observations.", "maya_research", "done", "high", date(2026, 12, 10)),
            ("Civic Climbers", "Build shade kit mock-up", "Create a scale model for facilities review.", "dev_student", "in_progress", "high", date(2026, 12, 22)),
            ("Circular Campus", "Baseline plate waste", "Run a one-week audit in the three canteens.", "maya_research", "done", "high", date(2026, 12, 8)),
            ("Circular Campus", "Test surplus handoff", "Confirm the food-safety process with community kitchens.", "farhan_maker", "review", "medium", date(2026, 12, 19)),
            ("Water Watchers", "Install sensor test rig", "Bench-test acoustic readings against controlled leaks.", "dev_student", "in_progress", "high", date(2027, 1, 12)),
            ("Step-Free City", "Walk the pilot route", "Document barriers and identify volunteer pick-up points.", "farhan_maker", "done", "medium", date(2026, 11, 29)),
        ]
        for team_name, title, description, assignee, status, priority, due_date in tasks:
            Task.objects.update_or_create(team=teams[team_name], title=title, defaults={"description": description, "assigned_to": users[assignee], "status": status, "priority": priority, "due_date": due_date})

        messages = [
            ("Civic Climbers", "dev_student", "The stop audit is in. The worst heat exposure is between 1–3pm, so the first prototype needs shade before anything else."),
            ("Civic Climbers", "noor_mentor", "Great evidence base. Consider maintenance and cleaning access in the first facilities conversation."),
            ("Circular Campus", "maya_research", "The first audit shows plate waste rises on two specific menu days. We can now test smaller default portions."),
            ("Water Watchers", "noor_mentor", "The sensor rig should record false positives as carefully as leaks—operations teams need confidence in the alerts."),
        ]
        for team_name, username, body in messages:
            TeamMessage.objects.get_or_create(team=teams[team_name], author=users[username], body=body)

        comments = [
            ("Cooler bus stops for heat-safe commutes", "noor_mentor", "A strong pilot will define a simple comfort metric before installation: shaded waiting area, perceived heat, and dwell time.", True),
            ("Earlier support for adolescent mental wellbeing", "isha_mentor", "Please co-design the language with young people and make the route to professional help clear at every point.", True),
            ("Smarter market links for smallholder farmers", "farhan_maker", "Could the early pilot run through existing farmer producer groups rather than requiring an entirely new app?", False),
        ]
        for challenge_title, username, body, is_mentor_feedback in comments:
            ChallengeComment.objects.get_or_create(challenge=challenge_map[challenge_title], author=users[username], body=body, defaults={"is_mentor_feedback": is_mentor_feedback})

        mentors = [
            ("noor_mentor", "AquaSense Labs", "IoT systems, water resilience, pilot design", "I help teams move from a promising prototype to a field-ready service, with particular experience in sensing and operations."),
            ("isha_mentor", "Healthy Neighbourhoods Collective", "Inclusive service design, youth wellbeing, community research", "I support teams to design responsibly with people who will use the service—not just for them."),
        ]
        mentor_profiles = {}
        for username, org_name, expertise, bio in mentors:
            mentor, _ = MentorProfile.objects.update_or_create(user=users[username], defaults={"organization": orgs[org_name], "expertise": expertise, "bio": bio, "available_hours_per_month": 6})
            mentor_profiles[username] = mentor
        MentorRequest.objects.get_or_create(student=users["dev_student"], mentor=mentor_profiles["noor_mentor"], challenge=challenge_map["Detect water leaks before they become shortages"], defaults={"note": "We would value feedback on validating acoustic sensor readings during our first field test.", "status": MentorRequest.Status.ACCEPTED})

        badges = [("First Spark", "Submitted a first solution proposal.", "✦", 75), ("Bridge Builder", "Contributed across a collaborative team.", "↔", 300), ("Pilot Pioneer", "Moved a solution into prototype development.", "⚑", 600)]
        for name, description, icon, points_required in badges:
            badge, _ = Badge.objects.update_or_create(name=name, defaults={"description": description, "icon": icon, "points_required": points_required})
            for profile in UserProfile.objects.filter(points__gte=points_required):
                Achievement.objects.get_or_create(user=profile.user, badge=badge)

        self.stdout.write(self.style.SUCCESS(
            f"Synthetic demo data ready: {Challenge.objects.count()} challenges, "
            f"{Solution.objects.count()} solutions, and {Organization.objects.count()} organisations."
        ))
        self.stdout.write("Local demo login: demo_admin / CivicConnect2026!")
