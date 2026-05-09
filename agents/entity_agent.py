"""
GICAP - Entity Resolution Agent
Extracts geopolitical entities and relationships from raw text.
Uses HuggingFace Inference API (free) - zero local GPU needed.
"""

import json
import os
import sys
import time
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.schemas import Entity, Relationship, ExtractedKnowledge, EntityType


EXTRACTION_PROMPT = """You are an expert geopolitical intelligence analyst working for a defense agency. You have deep knowledge of world leaders, alliances, military organizations, and geopolitical dynamics.

Given the text below, produce a COMPREHENSIVE intelligence picture while respecting STRICT QUERY ISOLATION. 

QUERY ISOLATION RULES:
- If the query is highly localized (e.g., domestic politics, regional court case), DO NOT pull in global superpowers or global alliances unless they are directly involved in the text.
- If the query is international/global, expand normally.

ENRICHMENT RULES (Only apply to relevant entities):
1. LEADERS: For every relevant country mentioned, include the current head of state/government and key military/diplomatic figures.
2. ORGANIZATIONS: Include relevant forces/agencies.
3. ALLIANCES & HOSTILITIES: Map the web of alliances, rivalries, trade dependencies, and proxy relationships between relevant parties.
4. THREAT LEVELS: In each entity description, note if the posture is CRITICAL/HOSTILE/ELEVATED/WATCHING/STABLE.

RELATIONSHIP CONTEXT:
For EVERY relationship, you MUST explain the deep context:
- `cause`: The origin, reason, or historical basis for why this relationship exists.
- `impact`: How this specific relationship impacts the user's primary query/situation.

Entity types: Person, Organization, Country, Event
Relationship types: LEADS, ALLIED_WITH, HOSTILE_TO, TRADES_WITH, SANCTIONED, MEMBER_OF, SUPPORTS, OPPOSES, MET_WITH, DEPLOYED_IN, PROXY_OF, FUNDS, INTELLIGENCE_SHARING, ARMS_SUPPLIER

Return ONLY valid JSON, no markdown, no commentary:
{
  "entities": [
    {"name": "ENTITY NAME", "type": "Country|Person|Organization|Event", "description": "role + threat posture", "aliases": ["alias1"]}
  ],
  "relationships": [
    {
      "source_entity": "NAME1", 
      "target_entity": "NAME2", 
      "relationship_type": "TYPE", 
      "evidence": "reasoning or known fact",
      "cause": "Historical or causal basis for the relationship",
      "impact": "Specific impact this relation has on the current situation",
      "confidence": 0.9
    }
  ]
}

Produce enough entities and relationships to fully map the RELEVANT ecosystem.

TEXT TO ANALYZE:
"""


class EntityResolutionAgent:
    """Extracts entities and relationships using HuggingFace Inference API."""

    # Free models on HF Inference API
    MODELS = [
        "Qwen/Qwen3-30B-A3B-Thinking-2507",    # Primary: MoE 30B (3B active), efficient + smart
        "Qwen/Qwen2.5-72B-Instruct",            # Fallback: large Qwen
        "Qwen/Qwen2.5-7B-Instruct",             # Backup: smaller Qwen
    ]

    def __init__(self, hf_token: str):
        from huggingface_hub import InferenceClient
        self.client = InferenceClient(token=hf_token)
        self._model = self.MODELS[0]
        print(f"[AGENT] Entity Resolution Agent initialized (HuggingFace: {self._model})")

    def extract(self, text: str) -> ExtractedKnowledge:
        """Extract entities and relationships from raw text."""
        print(f"[AGENT] Analyzing text ({len(text)} chars)...")

        messages = [
            {"role": "user", "content": EXTRACTION_PROMPT + text.strip()}
        ]

        raw = ""
        for model in self.MODELS:
            try:
                print(f"[AGENT] Trying model: {model}...")
                response = self.client.chat_completion(
                    messages=messages,
                    model=model,
                    max_tokens=4000,
                    temperature=0.1,
                )
                raw = response.choices[0].message.content.strip()
                self._model = model
                break
            except Exception as e:
                err = str(e)
                if "rate limit" in err.lower() or "429" in err:
                    print(f"[AGENT] Rate limited on {model}, waiting 10s...")
                    time.sleep(10)
                elif "loading" in err.lower():
                    print(f"[AGENT] Model {model} is loading, waiting 20s...")
                    time.sleep(20)
                    try:
                        response = self.client.chat_completion(
                            messages=messages, model=model,
                            max_tokens=4000, temperature=0.1,
                        )
                        raw = response.choices[0].message.content.strip()
                        self._model = model
                        break
                    except Exception:
                        pass
                else:
                    print(f"[WARN] Model {model} failed: {err[:100]}")
                continue

        if not raw:
            print("[ERROR] All models failed. Try again in a minute.")
            return ExtractedKnowledge(entities=[], relationships=[])

        # Strip Qwen3 Thinking model's <think>...</think> reasoning tags
        import re
        raw = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL).strip()

        # Strip markdown code fences if present
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[1] if "\n" in raw else raw[3:]
            if raw.endswith("```"):
                raw = raw[:-3]
            raw = raw.strip()

        # Extract JSON from response (model may include extra text)
        json_str = self._extract_json(raw)
        if not json_str:
            print(f"[ERROR] Could not find valid JSON in response")
            print(f"[DEBUG] Raw response:\n{raw[:500]}")
            return ExtractedKnowledge(entities=[], relationships=[])

        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            print(f"[ERROR] JSON parse failed: {e}")
            print(f"[DEBUG] Extracted JSON:\n{json_str[:500]}")
            return ExtractedKnowledge(entities=[], relationships=[])

        # Parse into Pydantic models
        entities = []
        for ent in data.get("entities", []):
            try:
                entities.append(Entity(
                    name=ent["name"],
                    type=EntityType(ent["type"]),
                    description=ent.get("description"),
                    aliases=ent.get("aliases", []),
                ))
            except (ValueError, KeyError):
                pass  # Skip malformed

        relationships = []
        for rel in data.get("relationships", []):
            try:
                relationships.append(Relationship(
                    source_entity=rel["source_entity"],
                    target_entity=rel["target_entity"],
                    relationship_type=rel["relationship_type"],
                    evidence=rel.get("evidence", ""),
                    confidence=float(rel.get("confidence", 0.5)),
                ))
            except (ValueError, KeyError):
                pass  # Skip malformed

        result = ExtractedKnowledge(entities=entities, relationships=relationships)
        print(f"[AGENT] Extracted {len(result.entities)} entities, {len(result.relationships)} relationships")
        return result

    def _extract_json(self, text: str) -> str:
        """Find and extract the JSON object from LLM response text."""
        # Try to find JSON between braces
        depth = 0
        start = -1
        for i, ch in enumerate(text):
            if ch == '{':
                if depth == 0:
                    start = i
                depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0 and start >= 0:
                    candidate = text[start:i+1]
                    try:
                        json.loads(candidate)
                        return candidate
                    except json.JSONDecodeError:
                        start = -1  # Try next JSON block
        return ""


def display_results(knowledge: ExtractedKnowledge):
    """Print extracted knowledge in a tactical format."""
    print("\n" + "=" * 70)
    print("  GICAP // ENTITY RESOLUTION AGENT - EXTRACTION REPORT")
    print("=" * 70)

    print(f"\n  TIMESTAMP: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  ENTITIES:  {len(knowledge.entities)}")
    print(f"  RELATIONS: {len(knowledge.relationships)}")

    print("\n  -- ENTITIES " + "-" * 56)
    for e in knowledge.entities:
        icon = {"Country": "[C]", "Person": "[P]", "Organization": "[O]", "Event": "[E]"}.get(e.type.value, "[?]")
        desc = (e.description or "")[:60]
        print(f"  {icon}  {e.name:<25} [{e.type.value:<12}]  {desc}")

    print("\n  -- RELATIONSHIPS " + "-" * 51)
    for r in knowledge.relationships:
        conf_pct = f"{r.confidence:.0%}"
        print(f"  {r.source_entity:<20} --[{r.relationship_type}]--> {r.target_entity:<20}  {conf_pct}")
        if r.evidence:
            ev = r.evidence[:80].encode('ascii', errors='replace').decode('ascii')
            print(f"     \"{ev}\"")

    print("\n" + "=" * 70)


# --- CLI TEST RUNNER ---
if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    hf_token = os.getenv("HF_TOKEN")
    if not hf_token or hf_token == "your_huggingface_token_here":
        print("[ERROR] Set your HF_TOKEN in .env file")
        print("        Get a free token at: https://huggingface.co/settings/tokens")
        sys.exit(1)

    sample_text = """
    Tensions escalated sharply in Eastern Europe as Russia amassed over 100,000 troops
    near the Ukrainian border. President Vladimir Putin warned NATO against further
    eastward expansion, while Ukrainian President Volodymyr Zelensky called for
    emergency consultations with Western allies.

    The United States, through Secretary of State Antony Blinken, pledged additional
    military aid to Ukraine worth $2.5 billion, including advanced air defense systems.
    The European Union announced a new round of sanctions targeting Russian energy
    exports and major financial institutions including Sberbank and Gazprom.

    Meanwhile, Chinese President Xi Jinping held a strategic meeting with Putin in
    Beijing, reaffirming their "no limits" partnership. India maintained its neutral
    stance, continuing to purchase discounted Russian oil despite pressure from
    Western nations. Turkey's President Erdogan offered to mediate peace talks
    between the two sides.

    NATO Secretary General Jens Stoltenberg activated the alliance's rapid response
    force and deployed additional battalions to Poland and the Baltic states.
    """

    agent = EntityResolutionAgent(hf_token)
    knowledge = agent.extract(sample_text)
    display_results(knowledge)
