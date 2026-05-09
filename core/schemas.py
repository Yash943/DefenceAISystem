from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from enum import Enum

# --- Enums ---
class Severity(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"

class EntityType(str, Enum):
    PERSON = "Person"
    ORGANIZATION = "Organization"
    COUNTRY = "Country"
    EVENT = "Event"

# --- Models ---
class RawEvent(BaseModel):
    """Data ingested from an OSINT source."""
    source_name: str
    published_date: datetime
    content: str
    url: Optional[str] = None

class Entity(BaseModel):
    """A geopolitical actor or concept."""
    name: str
    type: EntityType
    description: Optional[str] = None
    aliases: List[str] = Field(default_factory=list)

class Relationship(BaseModel):
    """A directed edge between two entities."""
    source_entity: str
    target_entity: str
    relationship_type: str  # e.g., "ALLIED_WITH", "LEADS", "SANCTIONED"
    evidence: str
    confidence: float = Field(ge=0.0, le=1.0)
    cause: Optional[str] = None
    impact: Optional[str] = None

class ExtractedKnowledge(BaseModel):
    """The structured output from the NLP/Entity Agent."""
    entities: List[Entity]
    relationships: List[Relationship]

class BehavioralProfile(BaseModel):
    """Behavioral profile for a key decision-maker or state actor."""
    entity_name: str
    decision_style: str  # e.g., "Cautious/Calculated", "Impulsive/Aggressive"
    risk_tolerance: str  # e.g., "High", "Low", "Moderate"
    key_motivations: List[str]
    historical_analogies: List[str]
    predictive_indicators: List[str]

class ImpactDimension(BaseModel):
    category: str # "Military", "Economic", "Political", "Humanitarian", "Diplomatic"
    severity: Severity
    description: str
    timeframe: str # "Immediate", "Short-Term", "Long-Term"

class ImpactAssessment(BaseModel):
    """Impact of an event on a specific entity."""
    entity_name: str
    impacts: List[ImpactDimension]
    overall_risk_level: Severity
