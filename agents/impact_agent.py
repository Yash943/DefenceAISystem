import json
import os
import sys
import time
from typing import List

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.schemas import Entity, ImpactAssessment, ImpactDimension, Severity

IMPACT_PROMPT = """You are a senior strategic risk analyst for a defense intelligence agency.
Your task is to assess the multi-dimensional impact of a recent geopolitical event on a specific entity (country, organization, or person).

TARGET ENTITY: {entity_name}
ENTITY TYPE: {entity_type}

Given the current intelligence context, analyze how this event specifically affects the target entity. Evaluate the Military, Economic, Political, and Humanitarian impacts.

Return ONLY valid JSON in this exact format:
{{
  "entity_name": "{entity_name}",
  "overall_risk_level": "LOW|MEDIUM|HIGH|CRITICAL",
  "impacts": [
    {{
      "category": "Economic",
      "severity": "LOW|MEDIUM|HIGH|CRITICAL",
      "description": "Specific details on how their economy/trade is affected.",
      "timeframe": "Immediate|Short-Term|Long-Term"
    }},
    {{
      "category": "Political",
      "severity": "LOW|MEDIUM|HIGH|CRITICAL",
      "description": "Specific details on domestic or diplomatic political fallout.",
      "timeframe": "Immediate|Short-Term|Long-Term"
    }}
  ]
}}

Generate at least 2 to 4 impact dimensions (e.g., Military, Economic, Political, Humanitarian, or Diplomatic) that are highly relevant to this entity.
Do NOT include any markdown formatting, thoughts, or extra text. ONLY return the JSON object.

CONTEXT / RECENT ACTIVITY:
{context}
"""

class ImpactAssessmentAgent:
    """Evaluates how geopolitical events affect specific entities."""
    
    def __init__(self, hf_token: str = None):
        self.hf_token = hf_token or os.getenv("HF_TOKEN")
        if not self.hf_token:
            raise ValueError("HF_TOKEN is required for ImpactAssessmentAgent")
            
        from huggingface_hub import InferenceClient
        self.client = InferenceClient(token=self.hf_token)
        # Using same capable instruction model
        self._model = "Qwen/Qwen2.5-72B-Instruct"

    def assess(self, entity: Entity, context: str) -> ImpactAssessment:
        """Generate an impact assessment for a single entity."""
        prompt = IMPACT_PROMPT.format(
            entity_name=entity.name,
            entity_type=entity.type.value,
            context=context[:2500] # Limit context length
        )
        
        messages = [
            {"role": "system", "content": "You are an impact assessment AI. Always output strictly valid JSON without markdown blocks."},
            {"role": "user", "content": prompt}
        ]
        
        for attempt in range(3):
            try:
                response = self.client.chat_completion(
                    messages=messages,
                    model=self._model,
                    max_tokens=1500,
                    temperature=0.2, 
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
                return ImpactAssessment(**data)
                
            except json.JSONDecodeError as e:
                print(f"[ImpactAgent] JSON decode error: {e}\nRaw output: {raw}")
                if attempt == 2:
                    raise RuntimeError(f"Failed to parse JSON for {entity.name}")
            except Exception as e:
                if "rate limit" in str(e).lower() or "loading" in str(e).lower():
                    time.sleep((attempt + 1) * 5)
                else:
                    print(f"[ImpactAgent] API error: {e}")
                    if attempt == 2:
                        raise e
                        
        raise RuntimeError("Failed to generate impact assessment after 3 attempts.")
