
import asyncio
from dotenv import load_dotenv
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agents.agent import root_agent

load_dotenv()

async def main():
    app_name = "ecommerce_recovery"
    user_id = "demo_user"

    session_service = InMemorySessionService()

    runner = Runner(
        agent=root_agent,
        app_name=app_name,
        session_service=session_service,
    )

    session = await session_service.create_session(
        app_name=app_name,
        user_id=user_id,
    )

    message = types.Content(
        role="user",
        parts=[
            types.Part.from_text(
                text="""
                INCIDENT: INC-2026-001

                An e-commerce checkout deployment was completed.
                Following deployment:

                - Payments are succeeding.
                - Orders are not being created.
                - Payment success events are missing from the
                  order processing service.
                - Multiple customers report being charged without
                  receiving order confirmation.

                Investigate this incident.

                Identify likely root causes, evidence required,
                investigation steps and severity.
                """
            )
        ],
    )

    print("\nStarting ADK investigation...\n")

    async for event in runner.run_async(
        user_id=user_id,
        session_id=session.id,
        new_message=message,
    ):
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text and event.is_final_response():
                    print("\nINVESTIGATION RESULT:\n")
                    print(part.text)

    await runner.close()


if __name__ == "__main__":
    asyncio.run(main())

