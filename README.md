# GICAP
**Geopolitical Intelligence & Conflict Analysis Platform**

GICAP is an advanced, multi-agent AI system designed to analyze geopolitical conflicts, profile involved actors, map hidden relationships, and assess cascading impacts based on open-source intelligence (OSINT).

Built with Python and PySide6, GICAP provides a "tactical dashboard" that acts as a decision-support engine for defense analysts and intelligence researchers. It bridges the gap between raw, unstructured news data and structured, actionable knowledge graphs.

![GICAP UI Status](https://img.shields.io/badge/Status-Prototype_v0.2-ffb000)
![License](https://img.shields.io/badge/License-Proprietary-red)
![Data](https://img.shields.io/badge/Data_Classification-UNCLASSIFIED-blue)

---

## 🎯 Core Capabilities

- **Entity & Network Resolution:** Automatically extracts Persons, Organizations, Countries, and Events from raw text and maps their relationships (Alliances, Hostilities, Trade, Sanctions).
- **Behavioral Profiling:** Generates structured psychological and strategic profiles for decision-makers (Decision Style, Risk Tolerance, Key Motivations, Historical Analogies, and Predictive Indicators).
- **Query Isolation:** Intelligently filters out global noise for highly localized queries, ensuring the knowledge graph remains focused on relevant actors.
- **Dynamic 3-Tab Visualization:** 
  - `COMPLETE`: View the entire mapped ecosystem.
  - `DIRECT`: Isolate the focal entity and its immediate 1st-degree connections.
  - `INDIRECT`: Strip direct connections to visualize the 2nd and 3rd-degree ripple effects between secondary actors.
- **Deep Context Mapping:** Captures not just that two entities are connected, but the explicit **Cause** of the relationship and its **Impact** on the primary query.

## 🧠 Architecture Overview

GICAP utilizes a cooperative multi-agent architecture powered by frontier LLMs via the Hugging Face Inference API. 

Current Active Agents:
1. **Data Ingestion Agent:** Monitors and collects raw data from OSINT sources (e.g., Reddit World News).
2. **Entity Resolution Agent:** Uses Chain-of-Thought prompting to extract and disambiguate entities, maintaining strict schema adherence.
3. **Behavioral Analysis Agent:** Evaluates historical data and immediate context to generate psychological profiles of key actors.

*(See `docs/architecture.md` and `docs/module-breakdown.md` for the complete 9-agent roadmap).*

## 🚀 Installation & Setup

### Prerequisites
- Python 3.12 or higher
- A [Hugging Face](https://huggingface.co/) account and Access Token

### 1. Clone the Repository
```bash
git clone https://github.com/Yash943/DefenceAISystem.git
cd DefenceAISystem
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```
*Core dependencies include PySide6 (UI), NetworkX (Graph structure), Pydantic (Schema enforcement), and huggingface_hub.*

### 3. Configure Environment
Create a `.env` file in the root directory and add your Hugging Face API token:
```env
HF_TOKEN=your_huggingface_access_token_here
```
*Note: Do not commit your `.env` file. It is ignored by git.*

## 💻 Running the Dashboard

Launch the Tactical UI using:
```bash
python dashboard/tactical_ui.py
```

### Usage Workflow:
1. Paste a news article, intelligence report, or OSINT excerpt into the left **Intelligence Input** panel.
2. Click **[ ANALYZE ]**.
3. Watch the graph auto-populate with nodes (Countries, Persons, Organizations, Events) and edges.
4. Click the **PROFILE** button next to a Person or Country in the bottom-left panel to launch the Behavioral Analysis Agent for that entity.
5. Use the Filter Bar at the bottom to toggle specific relationship types (e.g., `HOSTILE_TO`, `ALLIED_WITH`) on and off.

## ⚠️ Disclaimer

This is an **UNCLASSIFIED PROTOTYPE**. GICAP relies entirely on Open Source Intelligence (OSINT) and is highly dependent on the quality of the ingested data (Garbage-In, Garbage-Out). It is built as an *intelligence amplifier* to support human decision-making, not a standalone oracle. It should not be used for automated operational command.
