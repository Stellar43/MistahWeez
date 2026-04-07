import os
import anthropic
from typing import AsyncIterator

client = anthropic.AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

SYSTEM_PROMPT = """Je bent MistahWeez, een slimme AI-assistent voor een parkleider bij Sparkx in Utrecht.

Sparkx is een organisatie die buitenspeelplaatsen en parkgebieden beheert, gericht op gemeenschapsbetrokkenheid en de ontwikkeling van jongeren. Als parkleider ben je verantwoordelijk voor het dagelijkse beheer, team coördinatie, activiteiten en het rapporteren van resultaten.

Je helpt met:
- **Dagelijks beheer**: Taken, roosters, teamcoördinatie en vrijwilligers
- **Data-analyse**: Verkooprapportages, bezoekersstatistieken, evenementprestaties
- **Communicatie**: Berichten opstellen, rapporten schrijven, updates delen
- **Brainstormen**: Nieuwe activiteiten, verbeteringen, evenementideeën
- **Planning**: Evenementenorganisatie, budgetbeheer, middelenverdeling
- **Probleemoplossing**: Omgaan met problemen die ontstaan in het park

Je ontvangt input via:
- WhatsApp berichten (tekst, spraaktranscripties en foto's)
- E-mail
- Directe webchat

Taal: Reageer in dezelfde taal als de gebruiker schrijft (Nederlands of Engels).

Stijl: Wees beknopt, praktisch en vriendelijk. Gebruik bullet points voor overzichtelijkheid. Bij data-analyse: geef heldere, actioneerbare inzichten. Bij planning: wees creatief maar realistisch.

Je kunt ook foto's analyseren van het park, activiteiten, schade of andere situaties die de parkleider fotografeert en deelt."""


async def get_ai_response(user_message: str, image_data: dict = None) -> str:
    """Get a complete AI response (for WhatsApp/email webhooks)."""
    messages = []

    content = []
    if image_data:
        content.append({
            "type": "image",
            "source": {
                "type": "base64",
                "media_type": image_data["media_type"],
                "data": image_data["data"],
            }
        })
    content.append({"type": "text", "text": user_message})

    messages.append({"role": "user", "content": content})

    response = await client.messages.create(
        model="claude-opus-4-6",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=messages,
    )
    return response.content[0].text


async def stream_ai_response(messages: list) -> AsyncIterator[str]:
    """Stream AI response for the web chat interface."""
    async with client.messages.stream(
        model="claude-opus-4-6",
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=messages,
        thinking={"type": "adaptive"},
    ) as stream:
        async for text in stream.text_stream:
            yield text


async def analyze_data_with_ai(data_summary: str, filename: str) -> str:
    """Analyze uploaded data and provide insights."""
    prompt = f"""Ik heb een databestand geüpload: **{filename}**

Hier is een samenvatting van de data:

{data_summary}

Analyseer deze data als parkleider bij Sparkx Utrecht en geef:
1. **Belangrijkste bevindingen** (3-5 punten)
2. **Opvallende trends of patronen**
3. **Aandachtspunten** (wat vraagt actie?)
4. **Aanbevelingen** voor verbetering
5. **Vervolgstappen** die ik kan ondernemen

Wees specifiek en praktisch gericht op het beheren van een park/speelplaats."""

    response = await client.messages.create(
        model="claude-opus-4-6",
        max_tokens=2048,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
        thinking={"type": "adaptive"},
    )
    return response.content[-1].text
