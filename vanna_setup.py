"""
vanna_setup.py
Initialises the Vanna 2.0 Agent with:
  - LLM Service  : Groq (llama-3.3-70b-versatile) via OpenAI-compatible API
  - Tools        : RunSqlTool, VisualizeDataTool, SaveQuestionToolArgsTool,
                   SearchSavedCorrectToolUsesTool
  - Memory       : DemoAgentMemory
  - DB Runner    : SqliteRunner (clinic.db)
  - User         : DefaultUserResolver (all requests treated as default user)
"""

import os
from dotenv import load_dotenv

from vanna import Agent, AgentConfig
from vanna import ToolRegistry
from vanna.core.user import UserResolver, User, RequestContext
from vanna.tools import RunSqlTool, VisualizeDataTool
from vanna.tools.agent_memory import SaveQuestionToolArgsTool, SearchSavedCorrectToolUsesTool
from vanna.integrations.sqlite import SqliteRunner
from vanna.integrations.local.agent_memory import DemoAgentMemory
from vanna.integrations.openai import OpenAILlmService

load_dotenv()

DB_PATH = "clinic.db"

# ─── Database schema description injected into Agent system prompt ────────────
DB_SCHEMA_DESCRIPTION = """
You are a medical clinic SQL assistant. The SQLite database 'clinic.db' contains:

TABLE patients (id, first_name, last_name, email, phone, date_of_birth, gender, city, registered_date)
TABLE doctors  (id, name, specialization, department, phone)
  - specializations: Dermatology, Cardiology, Orthopedics, General, Pediatrics
TABLE appointments (id, patient_id→patients.id, doctor_id→doctors.id, appointment_date DATETIME, status, notes)
  - status values: Scheduled | Completed | Cancelled | No-Show
TABLE treatments (id, appointment_id→appointments.id, treatment_name, cost REAL, duration_minutes INTEGER)
TABLE invoices   (id, patient_id→patients.id, invoice_date DATE, total_amount REAL, paid_amount REAL, status)
  - status values: Paid | Pending | Overdue

IMPORTANT:
- Always use strftime('%Y-%m', appointment_date) for monthly grouping on appointments.
- Use date('now', '-N months') for relative date filtering.
- All foreign keys are INTEGER references; always JOIN correctly.
- Only generate SELECT queries. Never INSERT, UPDATE, DELETE, or DROP.
"""


# ─── Default User Resolver ───────────────────────────────────────────────────

class DefaultUserResolver(UserResolver):
    """Treats every request as a single default user — suitable for single-tenant demo."""

    _default_user = User(
        id="default",
        username="clinic_user",
        email="user@clinic.local",
        group_memberships=["user"],
    )

    async def resolve_user(self, request_context: RequestContext) -> User:
        return self._default_user


# ─── Agent factory ───────────────────────────────────────────────────────────

# Module-level shared memory so seed_memory.py can access the same instance
_shared_memory: DemoAgentMemory | None = None


def get_shared_memory() -> DemoAgentMemory:
    global _shared_memory
    if _shared_memory is None:
        _shared_memory = DemoAgentMemory(max_items=10_000)
    return _shared_memory


def build_agent(db_path: str = DB_PATH) -> Agent:
    """
    Construct and return a fully-wired Vanna 2.0 Agent.

    LLM Provider: Groq (free tier)
      Model: llama-3.3-70b-versatile
      Set GROQ_API_KEY in .env
    """
    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key:
        raise EnvironmentError(
            "GROQ_API_KEY not found. "
            "Please set it in your .env file or environment. "
            "Get a free key at https://console.groq.com"
        )

    # 1. LLM Service — Groq via OpenAI-compatible endpoint
    llm_service = OpenAILlmService(
        model="llama-3.3-70b-versatile",
        api_key=groq_api_key,
        base_url="https://api.groq.com/openai/v1",
    )

    # 2. SQLite runner
    sql_runner = SqliteRunner(database_path=db_path)

    # 3. Agent Memory (shared so seed_memory.py can pre-populate it)
    agent_memory = get_shared_memory()

    # 4. Tool Registry
    registry = ToolRegistry()
    registry.register_local_tool(RunSqlTool(sql_runner=sql_runner), ["user"])
    registry.register_local_tool(VisualizeDataTool(), ["user"])
    registry.register_local_tool(SaveQuestionToolArgsTool(), ["user"])
    registry.register_local_tool(SearchSavedCorrectToolUsesTool(), ["user"])

    # 5. User Resolver
    user_resolver = DefaultUserResolver()

    # 6. Agent Config — disable streaming for REST API simplicity
    config = AgentConfig(
        max_tool_iterations=8,
        stream_responses=False,
        temperature=0.1,           # low temp = more deterministic SQL
    )

    # 7. Assemble Agent with schema in system prompt via a custom builder
    from vanna.core.system_prompt.default import DefaultSystemPromptBuilder

    class ClinicSystemPromptBuilder(DefaultSystemPromptBuilder):
        def build(self, *args, **kwargs) -> str:
            base = super().build(*args, **kwargs)
            return DB_SCHEMA_DESCRIPTION + "\n\n" + base

    agent = Agent(
        llm_service=llm_service,
        tool_registry=registry,
        user_resolver=user_resolver,
        agent_memory=agent_memory,
        config=config,
        system_prompt_builder=ClinicSystemPromptBuilder(),
    )

    return agent


# ─── Quick connectivity test ─────────────────────────────────────────────────

if __name__ == "__main__":
    print("🔧 Building Vanna 2.0 Agent...")
    agent = build_agent()
    print("✅ Agent built successfully.")
    print(f"   LLM    : Groq / llama-3.3-70b-versatile")
    print(f"   DB     : {DB_PATH}")
    print(f"   Tools  : RunSqlTool, VisualizeDataTool, SaveQuestionToolArgsTool, SearchSavedCorrectToolUsesTool")
    print(f"   Memory : DemoAgentMemory")
