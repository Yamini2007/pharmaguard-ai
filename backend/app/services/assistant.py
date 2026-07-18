import logging
import httpx
from app.core.config import get_settings
from app.schemas.risk import AssistantResponse

NOTICE = "Clinical decision support only. Do not start, stop, or change medication without a licensed clinician or pharmacist. Seek urgent care for severe symptoms."


def respond(message: str, medications: list[str]) -> AssistantResponse:
    medication_text = ", ".join(medications) if medications else "the medications you listed"
    text = message.lower()
    if any(word in text for word in ("chest pain", "faint", "trouble breathing", "suicidal", "overdose")):
        answer = "Those symptoms can be urgent. Contact local emergency services or an emergency clinician now; do not wait for an online interaction assessment."
        actions = ["Seek emergency assessment now", "Bring all medication containers", "Do not drive yourself if faint or severely unwell"]
    else:
        answer = f"I can help interpret interaction signals for {medication_text}. PharmaGuard uses FDA spontaneous-report patterns as one evidence source, but a signal cannot prove a drug caused an event. Ask your pharmacist to verify dose, kidney/liver considerations, timing, and all OTC/herbal products."
        actions = ["Run a risk assessment with the exact drug names", "Confirm all prescriptions and supplements with a pharmacist", "Review warnings and symptoms that need urgent care"]
    return AssistantResponse(answer=answer, safety_notice=NOTICE, suggested_actions=actions)


async def respond_with_ai(message: str, medications: list[str]) -> AssistantResponse:
    """Use a configured model for explanation, retaining a deterministic safety fallback."""
    fallback = respond(message, medications)
    settings = get_settings()
    if not settings.openai_api_key:
        return fallback
    instructions = ("You are PharmaGuard AI, a healthcare decision-support assistant. Explain medication safety and "
                    "pharmacovigilance evidence clearly, but never diagnose, prescribe, calculate doses, or encourage "
                    "starting/stopping medication. Urgently direct red-flag symptoms to emergency care. State uncertainty "
                    "and recommend pharmacist/prescriber review. Keep responses under 250 words.")
    prompt = f"Medications: {', '.join(medications) or 'not provided'}\nUser question: {message}"
    try:
        async with httpx.AsyncClient(timeout=20) as client:
            response = await client.post("https://api.openai.com/v1/responses", headers={"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"}, json={"model": settings.openai_model, "instructions": instructions, "input": prompt, "temperature": 0.2})
            response.raise_for_status()
            answer = response.json().get("output_text", "").strip()
        if answer:
            return AssistantResponse(answer=answer, safety_notice=NOTICE, suggested_actions=fallback.suggested_actions)
    except httpx.HTTPError as exc:
        logging.getLogger(__name__).warning("Configured AI assistant unavailable: %s", exc)
    return fallback
