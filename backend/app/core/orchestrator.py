
import re
from uuid import uuid4

from app.agents.registry import AGENT_INSTRUCTIONS
from app.core.workflow import analyze_request
from app.core.approvals import approval_store
from app.core.database import db
from app.providers.router import select_provider
from app.core.language import response_language_instruction


SIDE_EFFECT_PATTERNS = re.compile(
    r"\b(send|delete|remove|publish|post|push|deploy|purchase|buy|book|cancel|modify|edit|overwrite|transfer|submit)\b"
    r"|"
    r"\b(pathao|pathiye\s+dao|send\s+koro|delete\s+koro|remove\s+koro|"
    r"publish\s+koro|post\s+koro|push\s+koro|deploy\s+koro|buy\s+koro|"
    r"kine\s+nao|book\s+koro|cancel\s+koro|edit\s+koro|modify\s+koro|"
    r"overwrite\s+koro|transfer\s+koro|submit\s+koro|bhejo|bhej\s+do|"
    r"mita\s+do|hata\s+do|delete\s+karo|remove\s+karo|publish\s+karo|"
    r"post\s+karo|push\s+karo|deploy\s+karo|kharido|book\s+karo|"
    r"cancel\s+karo|badal\s+do|transfer\s+karo|submit\s+karo)\b"
    r"|"
    r"(পাঠাও|পাঠিয়ে দাও|মুছে দাও|ডিলিট করো|সরিয়ে দাও|প্রকাশ করো|"
    r"পোস্ট করো|বুক করো|বাতিল করো|কিনে নাও|জমা দাও|"
    r"भेजो|भेज दो|मिटा दो|हटा दो|डिलीट करो|प्रकाशित करो|"
    r"पोस्ट करो|बुक करो|रद्द करो|खरीदो|बदल दो|जमा करो)",
    re.IGNORECASE,
)


class Orchestrator:

    async def handle(
        self,
        message: str,
        conversation_id: str | None = None,
        requested_provider: str | None = None,
        local_only: bool = False,
        response_language: str = "auto",
        on_delta=None,
    ):

        # 1. Initialize conversation
        conversation_id = conversation_id or str(uuid4())

        # 2. Run intelligence workflow
        workflow_state = analyze_request(message)

        agent = workflow_state["agent"]
        detected_language = workflow_state["detected_language"]
        intent = workflow_state["intent"]
        script = workflow_state["script"]

        # 3. Store user message
        db.add_message(
            conversation_id,
            "user",
            message,
            agent=agent,
        )

        # 4. Safety and approval gate
        if SIDE_EFFECT_PATTERNS.search(message):

            approval = approval_store.create(
                action="review_user_requested_action",
                description=message,
                agent=agent,
            )

            reply = (
                "I have prepared this request for your review. "
                "Nothing has been sent, changed, deleted, published or executed."
            )

            db.add_message(
                conversation_id,
                "assistant",
                reply,
                agent=agent,
                provider="approval_gate",
            )

            return {
                "conversation_id": conversation_id,
                "agent": agent,
                "detected_language": detected_language,
                "intent": intent,
                "script": script,
                "provider": "approval_gate",
                "reply": reply,
                "approval_required": True,
                "approval": approval,
                "execution_status": "awaiting_approval",
            }

        # Live retrieval never delegates tool execution or source URLs to the model.
        from app.core.live_internet import classify_live, retrieve, render_sources
        kind = classify_live(message)
        if kind:
            try:
                if kind in {"weather", "sports"}:
                    from app.core.live_feeds import answer_feed
                    reply = await answer_feed(message, kind, consent=not local_only,
                        local_only=local_only, language=detected_language if response_language=="auto" else response_language)
                else:
                    evidence = await retrieve(message, kind, consent=not local_only, local_only=local_only)
                    reply = render_sources(evidence)
                    import os
                    if os.getenv("JARVIS_GROUNDED_SELECTION_ENABLED")=="1" and requested_provider in (None,"auto","groq"):
                        from app.core.grounded_selection import grounded_answer
                        try:
                            reply = await grounded_answer(message, evidence, select_provider("groq", False))
                        except RuntimeError:
                            pass
            except (PermissionError, RuntimeError, ValueError, KeyError, TypeError, AttributeError):
                reply = "Live information is unavailable. Check internet consent and search configuration. I will not guess current facts."
            db.add_message(conversation_id, "assistant", reply, agent=agent, provider="live_search")
            return {"conversation_id": conversation_id, "agent": agent,
                    "detected_language": detected_language, "intent": intent, "script": script,
                    "provider": "live_search", "reply": reply, "approval_required": False,
                    "approval": None, "execution_status": "responded"}

        # 5. Select provider only after safety check
        provider = select_provider(
            requested_provider,
            local_only,
        )

        # 6. Load conversation history
        history = db.history(
            conversation_id,
            limit=12,
        )

        # 7. Build system prompt
        system_prompt = (
            "You are JARVIS, a helpful personal AI assistant. "
            "Be clear, practical and honest. "
            + response_language_instruction(
                response_language,
                detected_language,
                message,
            )
            + " "
            "Never claim to have performed actions or accessed "
            "tools that are not connected. "
             "Do not expose secrets. "
            "Preserve proper names exactly; ask for clarification if a name is ambiguous. Never substitute a different team or person without confirmation. "
            "Ask before consequential external actions. "
            f"Detected user intent: {intent}. "
            f"Selected specialist agent: {agent}. "
            f"User writing script: {script}. "
            "Use detected intent as context, not as an absolute "
            "restriction. Fulfil the user's actual request. "
            + AGENT_INSTRUCTIONS[agent]
        )

        # 8. Generate response
        if on_delta is not None and requested_provider == "groq" and hasattr(provider, "stream"):
            chunks = []
            async for delta in provider.stream(system_prompt, history):
                chunks.append(delta)
                await on_delta(delta)
            reply = "".join(chunks)
        else:
            reply = await provider.generate(system_prompt, history)

        # 9. Store assistant response
        db.add_message(
            conversation_id,
            "assistant",
            reply,
            agent=agent,
            provider=provider.name,
        )

        # 10. Return structured response
        return {
            "conversation_id": conversation_id,
            "agent": agent,
            "detected_language": detected_language,
            "intent": intent,
            "script": script,
            "provider": provider.name,
            "reply": reply,
            "approval_required": False,
            "approval": None,
            "execution_status": "responded",
        }


orchestrator = Orchestrator()
