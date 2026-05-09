import json
import os
import sys
import time
from typing import List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.schemas import Entity, BehavioralProfile

BEHAVIORAL_PROMPT = """You are a senior behavioral analyst for a defense intelligence agency. 
Your task is to generate a psychological and behavioral profile for the specified geopolitical decision-maker or state actor based on the provided context and your deep historical knowledge.

PROFILE TARGET: {entity_name}
ENTITY TYPE: {entity_type}

Given their past actions, tenure, speeches, and typical responses to crises, provide a structured behavioral profile.
Analyze how this actor historically handles pressure, makes decisions, and reacts to threats.

Return ONLY valid JSON in this exact format:
{{
  "entity_name": "{entity_name}",
  "decision_style": "Short phrase describing their style (e.g., Cautious/Calculated, Impulsive/Aggressive)",
  "risk_tolerance": "High, Low, or Moderate (with brief justification)",
  "key_motivations": [
    "Primary ideological, political, or economic driver 1",
    "Driver 2"
  ],
  "historical_analogies": [
    "Past event A where they exhibited similar behavior",
    "Past event B"
  ],
  "predictive_indicators": [
    "If X happens, they are highly likely to do Y",
    "Their 'red line' is Z"
  ]
}}

Provide 2-3 key motivations, 1-2 historical analogies, and 2-3 predictive indicators.
Do NOT include any markdown formatting, thoughts, or extra text. ONLY return the JSON object.

CONTEXT / RECENT ACTIVITY:
{context}
"""

class BehavioralAnalysisAgent:
    """Profiles decision-makers and state actors based on historical patterns and recent activity."""
    
    def __init__(self, hf_token: str = None):
        self.hf_token = hf_token or os.getenv("HF_TOKEN")
        if not self.hf_token:
            raise ValueError("HF_TOKEN is required for BehavioralAnalysisAgent")
            
        from huggingface_hub import InferenceClient
        self.client = InferenceClient(token=self.hf_token)
        self._model = "Qwen/Qwen2.5-72B-Instruct"

    def profile(self, entity: Entity, context: str) -> BehavioralProfile:
        """Generate a behavioral profile for a single entity."""
        prompt = BEHAVIORAL_PROMPT.format(
            entity_name=entity.name,
            entity_type=entity.type.value,
            context=context[:2000] # Limit context length
        )
        
        messages = [
            {"role": "system", "content": "You are a defense intelligence behavioral analyst. Always output strictly valid JSON without markdown blocks."},
            {"role": "user", "content": prompt}
        ]
        
        # Simple retry logic for rate limits
        for attempt in range(3):
            try:
                response = self.client.chat_completion(
                    messages=messages,
                    model=self._model,
                    max_tokens=1500,
                    temperature=0.2, # Low temp for consistency
                )
                raw = response.choices[0].message.content.strip()
                
                # Strip markdown if present
                if raw.startswith("```json"):
                    raw = raw[7:]
                if raw.startswith("```"):
                    raw = raw[3:]
                if raw.endswith("```"):
                    raw = raw[:-3]
                    
                data = json.loads(raw.strip())
                return BehavioralProfile(**data)
                
            except json.JSONDecodeError as e:
                print(f"[BehavioralAgent] JSON decode error: {e}\nRaw output: {raw}")
                if attempt == 2:
                    raise RuntimeError(f"Failed to parse JSON for {entity.name}")
            except Exception as e:
                if "rate limit" in str(e).lower() or "loading" in str(e).lower():
                    time.sleep((attempt + 1) * 5)
                else:
                    print(f"[BehavioralAgent] API error: {e}")
                    if attempt == 2:
                        raise e
                        
        raise RuntimeError("Failed to generate behavioral profile after 3 attempts.")
