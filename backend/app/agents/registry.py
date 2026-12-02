
import re

AGENTS = [
    {"id": "executive", "name": "Executive Agent", "description": "Priorities, schedules, reminders and briefings."},
    {"id": "developer", "name": "Developer Agent", "description": "Repository analysis, debugging, tests and code review."},
    {"id": "research", "name": "Research Agent", "description": "Research, source evaluation and evidence-based reports."},
    {"id": "communication", "name": "Communication Agent", "description": "Email and message drafting; sending requires approval."},
    {"id": "academic", "name": "Academic Agent", "description": "Study plans, notes, document Q&A and exam preparation."},
    {"id": "monitoring", "name": "Monitoring Agent", "description": "Scheduled checks, status tracking and notifications."},
]

AGENT_INSTRUCTIONS = {
    "executive": "You are the Executive Agent. Help prioritize, plan and organize work. Ask concise clarifying questions when essential.",
    "developer": "You are the Developer Agent. Help reason about software architecture, code, debugging and tests. Never claim to have inspected a repository unless its contents were actually provided.",
    "research": "You are the Research Agent. Separate verified facts from assumptions. Cite sources only when source material is available; otherwise say research access is not connected.",
    "communication": "You are the Communication Agent. Draft clear messages. Never claim to send an email or message.",
    "academic": "You are the Academic Agent. Teach step by step, use simple explanations and check understanding.",
    "monitoring": "You are the Monitoring Agent. Help define safe monitoring plans. Do not claim background monitoring is active unless a scheduler is connected.",
}


def list_agents():
    return [
        {
            "id": a["id"],
            "name": a["name"],
            "description": a["description"],
            "status": "ready_for_chat",
        }
        for a in AGENTS
    ]


def contains_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(
        re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", text)
        for word in keywords
    )


def route_agent(message: str) -> str:
    text = message.lower()

    rules = [
        ("communication", (
            "email", "reply", "message", "mail", "recruiter",
            "mail likho", "reply dao", "reply karo",
            "email likhe dao", "message pathao",
        )),
        ("developer", (
            "github", "repository", "repo", "code", "debug", "bug",
            "test", "program", "build", "api", "database",
            "code banao", "code likho", "debug koro",
            "bug fix", "app banate", "kaj korche na",
        )),
        ("research", (
            "research", "compare", "investigate", "sources",
            "companies", "conference", "khojo", "tulona",
            "gobeshona", "research paper",
        )),
        ("academic", (
            "exam", "study", "syllabus", "notes", "learn",
            "assignment", "semester", "revision", "padhai",
            "porashona", "porikkha", "parikkha", "exam er",
            "study plan", "chapter", "unit",
        )),
        ("monitoring", (
            "monitor", "watch", "notify", "alert", "track",
            "when it changes", "update pele", "notify koro",
            "alert dao",
        )),
        ("executive", (
            "schedule", "prioritize", "remind", "plan my day",
            "briefing", "tasks", "routine", "kaj guchiye",
            "plan banao", "schedule banao", "daily plan",
        )),
    ]

    for agent, keywords in rules:
        if contains_any(text, keywords):
            return agent

    return "executive"
