"""
GICAP - Tactical Command Interface (Live Mode)
Wired to Entity Agent + Knowledge Store for real-time intelligence display.
"""

import sys
import os
import math
import random
from datetime import datetime
from threading import Thread

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QFrame, QScrollArea, QSplitter, QSizePolicy,
    QTextEdit, QPushButton, QProgressBar, QDialog, QTextBrowser, QTabWidget
)
from PySide6.QtCore import Qt, QTimer, QPointF, Signal, QObject, Slot
from PySide6.QtGui import (
    QPainter, QColor, QPen, QFont, QBrush,
    QPainterPath, QRadialGradient, QLinearGradient
)

from core.knowledge_store import KnowledgeStore


# --- COLORS ---
class C:
    BG = QColor(8, 10, 15)
    BG2 = QColor(12, 16, 24)
    BORDER = QColor(30, 42, 56)
    GRID = QColor(20, 30, 40)
    GREEN = QColor(0, 255, 65)
    AMBER = QColor(255, 176, 0)
    RED = QColor(255, 50, 50)
    CYAN = QColor(0, 212, 255)
    WHITE = QColor(200, 210, 220)
    DIM = QColor(80, 100, 120)


# --- SIGNALS BRIDGE (thread-safe Qt signal) ---
class AgentSignals(QObject):
    finished = Signal(str)  # message
    error = Signal(str)     # error details
    behavioral_finished = Signal(object) # BehavioralProfile
    behavioral_error = Signal(str)
    impact_finished = Signal(object) # ImpactAssessment
    impact_error = Signal(str)

class BehavioralProfileDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Behavioral Profile Assessment")
        self.setMinimumSize(600, 500)
        self.setStyleSheet("""
            QDialog { background-color: #0c1018; border: 1px solid #1e2a38; }
            QLabel { color: #c8d2dc; font-family: Consolas; }
            QTextBrowser { background-color: #060a10; color: #00d4ff; border: 1px solid #1e2a38; font-family: Consolas; font-size: 11px; padding: 10px; }
            QPushButton { background-color: #1e2a38; color: #c8d2dc; border: none; padding: 6px; font-family: Consolas; font-weight: bold; }
            QPushButton:hover { background-color: #00d4ff; color: #080a0f; }
        """)
        lay = QVBoxLayout(self)
        self.header = QLabel("BEHAVIORAL PROFILE: Generating...")
        self.header.setStyleSheet("color: #ffb000; font-size: 14px; font-weight: bold;")
        lay.addWidget(self.header)
        
        self.text_browser = QTextBrowser()
        lay.addWidget(self.text_browser)
        
        btn_close = QPushButton("CLOSE")
        btn_close.clicked.connect(self.accept)
        lay.addWidget(btn_close)

    def set_profile(self, profile):
        self.header.setText(f"BEHAVIORAL PROFILE: {profile.entity_name}")
        self.header.setStyleSheet("color: #00d4ff; font-size: 14px; font-weight: bold;")
        
        html = f"""
        <h3 style="color:#00ff41; margin-bottom: 2px;">Decision Style</h3>
        <p style="color:#c8d2dc; margin-top: 0px;">{profile.decision_style}</p>
        
        <h3 style="color:#00ff41; margin-bottom: 2px;">Risk Tolerance</h3>
        <p style="color:#c8d2dc; margin-top: 0px;">{profile.risk_tolerance}</p>
        
        <h3 style="color:#ffb000; margin-bottom: 2px;">Key Motivations</h3>
        <ul style="color:#c8d2dc; margin-top: 0px;">
        """
        for m in profile.key_motivations:
            html += f"<li>{m}</li>"
        html += "</ul>"
        
        html += """<h3 style="color:#00d4ff; margin-bottom: 2px;">Historical Analogies</h3>
        <ul style="color:#c8d2dc; margin-top: 0px;">"""
        for h in profile.historical_analogies:
            html += f"<li>{h}</li>"
        html += "</ul>"
        
        html += """<h3 style="color:#ff3232; margin-bottom: 2px;">Predictive Indicators</h3>
        <ul style="color:#c8d2dc; margin-top: 0px;">"""
        for p in profile.predictive_indicators:
            html += f"<li>{p}</li>"
        html += "</ul>"
        
        self.text_browser.setHtml(html)

    def set_error(self, err):
        self.header.setText("ERROR")
        self.header.setStyleSheet("color: #ff3232; font-size: 14px; font-weight: bold;")
        self.text_browser.setText(f"Failed to generate profile:\n\n{err}")

class ImpactAssessmentDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Event Impact Assessment")
        self.setMinimumSize(600, 500)
        self.setStyleSheet("""
            QDialog { background-color: #0c1018; border: 1px solid #1e2a38; }
            QLabel { color: #c8d2dc; font-family: Consolas; }
            QTextBrowser { background-color: #060a10; color: #00d4ff; border: 1px solid #1e2a38; font-family: Consolas; font-size: 11px; padding: 10px; }
            QPushButton { background-color: #1e2a38; color: #c8d2dc; border: none; padding: 6px; font-family: Consolas; font-weight: bold; }
            QPushButton:hover { background-color: #00d4ff; color: #080a0f; }
        """)
        lay = QVBoxLayout(self)
        self.header = QLabel("IMPACT ASSESSMENT: Generating...")
        self.header.setStyleSheet("color: #ffb000; font-size: 14px; font-weight: bold;")
        lay.addWidget(self.header)
        
        self.text_browser = QTextBrowser()
        lay.addWidget(self.text_browser)
        
        btn_close = QPushButton("CLOSE")
        btn_close.clicked.connect(self.accept)
        lay.addWidget(btn_close)

    def set_assessment(self, assessment):
        self.header.setText(f"IMPACT ASSESSMENT: {assessment.entity_name} | RISK: {assessment.overall_risk_level.value}")
        if assessment.overall_risk_level.value == "CRITICAL":
            self.header.setStyleSheet("color: #ff3232; font-size: 14px; font-weight: bold;")
        elif assessment.overall_risk_level.value == "HIGH":
            self.header.setStyleSheet("color: #ffb000; font-size: 14px; font-weight: bold;")
        else:
            self.header.setStyleSheet("color: #00d4ff; font-size: 14px; font-weight: bold;")
        
        html = ""
        colors = {"Military": "#ff3232", "Economic": "#ffb000", "Political": "#00d4ff", "Humanitarian": "#00ff41", "Diplomatic": "#00d4ff"}
        
        for imp in assessment.impacts:
            col = colors.get(imp.category, "#c8d2dc")
            html += f"""
            <h3 style="color:{col}; margin-bottom: 2px; border-bottom: 1px solid #1e2a38;">{imp.category} Impact ({imp.severity.value})</h3>
            <p style="color:#8096a8; font-size: 9px; margin-top: 0px; margin-bottom: 4px;">Timeframe: {imp.timeframe}</p>
            <p style="color:#c8d2dc; margin-top: 0px; margin-bottom: 15px;">{imp.description}</p>
            """
            
        self.text_browser.setHtml(html)

    def set_error(self, err):
        self.header.setText("ERROR")
        self.header.setStyleSheet("color: #ff3232; font-size: 14px; font-weight: bold;")
        self.text_browser.setText(f"Failed to generate impact assessment:\n\n{err}")


# --- GRAPH CANVAS ---
class GraphCanvas(QWidget):
    """Renders the knowledge graph from the KnowledgeStore."""

    def __init__(self, store: KnowledgeStore):
        super().__init__()
        self.store = store
        self.setMinimumSize(400, 300)
        self.pulse = 0.0
        self.scan = 0.0
        self._positions: dict[str, tuple[float, float]] = {}
        self.focus_entity: str = ""  # Entity to center on
        self.hidden_rel_types: set[str] = set()  # Relationship types to hide
        self.graph_mode: str = "COMPLETE"  # COMPLETE, DIRECT, INDIRECT

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(40)

    def _tick(self):
        self.pulse += 0.05
        self.scan += 0.8
        if self.scan >= 360:
            self.scan -= 360
        self.update()

    def reset_layout(self):
        """Clear cached positions to force re-layout."""
        self._positions.clear()

    def set_focus_entity(self, name: str):
        self.focus_entity = name
        self.reset_layout()
        self.update()

    def _layout_nodes(self, nodes, w, h):
        """Layout with focus entity at center, connected nodes in inner ring, rest in outer ring."""
        if not nodes:
            return

        # Find focus entity (case-insensitive match)
        focus_name = ""
        if self.focus_entity:
            for node in nodes:
                if self.focus_entity.lower() in node["name"].lower():
                    focus_name = node["name"]
                    break

        # Get connected entities for inner ring placement
        edges = self.store.get_edges()
        connected = set()
        for e in edges:
            if e["source"] == focus_name:
                connected.add(e["target"])
            if e["target"] == focus_name:
                connected.add(e["source"])

        # Sort: focus first, connected second, rest last
        focus_nodes = [n for n in nodes if n["name"] == focus_name]
        inner_nodes = [n for n in nodes if n["name"] in connected and n["name"] != focus_name]
        outer_nodes = [n for n in nodes if n["name"] not in connected and n["name"] != focus_name]

        for node in nodes:
            name = node["name"]
            if name not in self._positions:
                if name == focus_name:
                    # CENTER
                    self._positions[name] = (0.5, 0.48)
                elif name in connected:
                    # Inner ring
                    idx = inner_nodes.index(node) if node in inner_nodes else 0
                    count = max(len(inner_nodes), 1)
                    angle = (2 * math.pi * idx) / count - math.pi / 2
                    r = 0.22
                    cx = 0.5 + r * math.cos(angle)
                    cy = 0.48 + r * math.sin(angle)
                    self._positions[name] = (max(0.08, min(0.92, cx)), max(0.08, min(0.92, cy)))
                else:
                    # Outer ring
                    idx = outer_nodes.index(node) if node in outer_nodes else 0
                    count = max(len(outer_nodes), 1)
                    angle = (2 * math.pi * idx) / count
                    r = 0.38
                    cx = 0.5 + r * math.cos(angle) + random.uniform(-0.02, 0.02)
                    cy = 0.48 + r * math.sin(angle) + random.uniform(-0.02, 0.02)
                    self._positions[name] = (max(0.06, min(0.94, cx)), max(0.06, min(0.94, cy)))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        painter.fillRect(0, 0, w, h, C.BG)

        nodes = self.store.get_nodes()
        edges = self.store.get_edges()

        # Find focus entity exact name if available
        focus_name = ""
        if self.focus_entity:
            for node in nodes:
                if self.focus_entity.lower() in node["name"].lower():
                    focus_name = node["name"]
                    break

        if focus_name and self.graph_mode != "COMPLETE":
            # Filter edges based on mode
            if self.graph_mode == "DIRECT":
                edges = [e for e in edges if e["source"] == focus_name or e["target"] == focus_name]
            elif self.graph_mode == "INDIRECT":
                edges = [e for e in edges if e["source"] != focus_name and e["target"] != focus_name]

            # Filter nodes based on visible edges (always keep focus node)
            active_node_names = {focus_name}
            for e in edges:
                active_node_names.add(e["source"])
                active_node_names.add(e["target"])
            nodes = [n for n in nodes if n["name"] in active_node_names]

        if not nodes:
            # Empty state
            painter.setPen(QPen(C.DIM))
            painter.setFont(QFont("Consolas", 12))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "AWAITING INTELLIGENCE DATA\nPaste text and click ANALYZE")
            painter.end()
            return

        self._draw_grid(painter, w, h)
        self._layout_nodes(nodes, w, h)

        # Filter edges by hidden relationship types
        visible_edges = [e for e in edges if e.get("relationship_type", "") not in self.hidden_rel_types]

        # Find nodes that have at least one visible edge
        connected_nodes = set()
        for e in visible_edges:
            connected_nodes.add(e["source"])
            connected_nodes.add(e["target"])

        # Draw visible edges
        for edge in visible_edges:
            src_pos = self._positions.get(edge["source"])
            tgt_pos = self._positions.get(edge["target"])
            if src_pos and tgt_pos:
                rel = edge.get("relationship_type", "")
                color = C.RED if rel in ("HOSTILE_TO", "OPPOSES", "SANCTIONED") else \
                        C.GREEN if rel in ("ALLIED_WITH", "SUPPORTS", "MEMBER_OF") else C.CYAN
                color.setAlpha(120)
                painter.setPen(QPen(color, 1.5))
                x1, y1 = src_pos[0] * w, src_pos[1] * h
                x2, y2 = tgt_pos[0] * w, tgt_pos[1] * h
                painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
                painter.setFont(QFont("Consolas", 7))
                painter.drawText(QPointF((x1+x2)/2 - 20, (y1+y2)/2 - 4), rel)

        # Draw nodes (dim if no visible edges, unless no filters active)
        has_filters = len(self.hidden_rel_types) > 0
        for node in nodes:
            pos = self._positions.get(node["name"])
            if pos:
                is_dim = has_filters and node["name"] not in connected_nodes
                self._draw_node(painter, node, pos[0]*w, pos[1]*h, dim=is_dim)

        # Scan sweep
        self._draw_scan(painter, w, h)

        # Title
        active = len(edges) - len(visible_edges)
        filter_txt = f" // {active} EDGES FILTERED" if active > 0 else ""
        painter.setPen(QPen(C.DIM))
        painter.setFont(QFont("Consolas", 9))
        painter.drawText(10, 18, f"KNOWLEDGE GRAPH // {self.store.node_count} NODES // {self.store.edge_count} EDGES{filter_txt}")
        painter.end()

    def _draw_grid(self, p, w, h):
        p.setPen(QPen(C.GRID, 1, Qt.PenStyle.DotLine))
        for x in range(0, w, 40):
            p.drawLine(x, 0, x, h)
        for y in range(0, h, 40):
            p.drawLine(0, y, w, y)

    def _draw_node(self, p, node, cx, cy, dim=False):
        ntype = node.get("type", "Unknown")
        pulse_v = abs(math.sin(self.pulse)) * 0.3 + 0.7
        if dim:
            pulse_v *= 0.25  # Heavily dim disconnected nodes

        color = C.CYAN
        if ntype == "Country":
            color = QColor(0, int(220*pulse_v), int(255*pulse_v))
        elif ntype == "Person":
            color = QColor(int(255*pulse_v), int(176*pulse_v), 0)
        elif ntype == "Organization":
            color = QColor(0, int(255*pulse_v), int(65*pulse_v))
        elif ntype == "Event":
            color = QColor(int(255*pulse_v), int(50*pulse_v), int(50*pulse_v))

        # Glow
        glow = QRadialGradient(cx, cy, 28)
        glow.setColorAt(0, QColor(color.red(), color.green(), color.blue(), 50))
        glow.setColorAt(1, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(glow))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QPointF(cx, cy), 28, 28)

        # Shape
        r = 13 if ntype == "Country" else 10
        p.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 40)))
        p.setPen(QPen(color, 2))

        if ntype == "Country":
            path = QPainterPath()
            for i in range(6):
                a = math.radians(60 * i - 30)
                px = cx + r * math.cos(a)
                py = cy + r * math.sin(a)
                if i == 0:
                    path.moveTo(px, py)
                else:
                    path.lineTo(px, py)
            path.closeSubpath()
            p.drawPath(path)
        elif ntype == "Person":
            p.drawEllipse(QPointF(cx, cy), r, r)
        else:
            path = QPainterPath()
            path.moveTo(cx, cy - r)
            path.lineTo(cx + r, cy)
            path.lineTo(cx, cy + r)
            path.lineTo(cx - r, cy)
            path.closeSubpath()
            p.drawPath(path)

        # Label
        p.setFont(QFont("Consolas", 7, QFont.Weight.Bold))
        p.setPen(QPen(C.WHITE))
        label = node["name"][:18]
        fm = p.fontMetrics()
        tw = fm.horizontalAdvance(label)
        p.drawText(QPointF(cx - tw/2, cy + r + 13), label)

    def _draw_scan(self, p, w, h):
        cx, cy = w*0.5, h*0.5
        a = math.radians(self.scan)
        ll = max(w, h) * 0.5
        ex, ey = cx + ll*math.cos(a), cy + ll*math.sin(a)
        grad = QLinearGradient(cx, cy, ex, ey)
        grad.setColorAt(0, QColor(0, 212, 255, 25))
        grad.setColorAt(1, QColor(0, 212, 255, 0))
        p.setPen(QPen(QBrush(grad), 1.5))
        p.drawLine(QPointF(cx, cy), QPointF(ex, ey))


# --- MAIN WINDOW ---
class GICAPDashboard(QMainWindow):

    def __init__(self, store: KnowledgeStore, hf_token: str):
        super().__init__()
        self.store = store
        self.hf_token = hf_token
        self.agent = None
        self.behavioral_agent = None
        self.impact_agent = None

        self.signals = AgentSignals()
        self.signals.finished.connect(self._on_analysis_done)
        self.signals.error.connect(self._on_analysis_error)
        self.signals.behavioral_finished.connect(self._on_behavioral_done)
        self.signals.behavioral_error.connect(self._on_behavioral_error)
        self.signals.impact_finished.connect(self._on_impact_done)
        self.signals.impact_error.connect(self._on_impact_error)

        self._build_ui()
        self._intel_entries: list[tuple[str, str, str]] = []

    def _build_ui(self):
        self.setWindowTitle("GICAP // GEOPOLITICAL INTELLIGENCE & CONFLICT ANALYSIS PLATFORM")
        self.setMinimumSize(1100, 650)
        self.setStyleSheet(self._stylesheet())

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        root.addWidget(self._build_banner())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet("QSplitter::handle { background-color: #1e2a38; }")

        splitter.addWidget(self._build_input_panel())
        splitter.addWidget(self._build_graph_panel())
        splitter.addWidget(self._build_intel_panel())
        splitter.setSizes([280, 520, 280])
        root.addWidget(splitter, 1)

        root.addWidget(self._build_status_bar())

    # --- Builders ---
    def _build_banner(self):
        f = QFrame()
        f.setFixedHeight(36)
        f.setStyleSheet("background-color: #060810; border-bottom: 1px solid #1e2a38;")
        lay = QHBoxLayout(f)
        lay.setContentsMargins(12, 0, 12, 0)
        t = QLabel("GICAP // GEOPOLITICAL INTELLIGENCE & CONFLICT ANALYSIS PLATFORM")
        t.setStyleSheet("color: #00d4ff; font-size: 12px; font-weight: bold; font-family: Consolas;")
        lay.addWidget(t)
        lay.addStretch()
        cl = QLabel("  UNCLASSIFIED // PROTOTYPE  ")
        cl.setStyleSheet("color: #ffb000; font-size: 11px; font-weight: bold; border: 1px solid #ffb000; background: #1a1200; padding: 2px 8px; font-family: Consolas;")
        lay.addWidget(cl)
        return f

    def _build_input_panel(self):
        panel = QFrame()
        panel.setFixedWidth(280)
        panel.setStyleSheet("background-color: #0c1018; border-right: 1px solid #1e2a38;")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)

        hdr = QLabel("  INTELLIGENCE INPUT")
        hdr.setStyleSheet("color: #00d4ff; font-size: 12px; font-weight: bold; padding: 6px; background: #0a1020; border-bottom: 1px solid #1e2a38; font-family: Consolas;")
        lay.addWidget(hdr)

        hint = QLabel("  Paste a news article or event report below:")
        hint.setStyleSheet("color: #506478; font-size: 9px; padding: 6px 8px; font-family: Consolas;")
        lay.addWidget(hint)

        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText("Paste geopolitical text here...")
        self.text_input.setStyleSheet("""
            QTextEdit {
                background-color: #0f1520; color: #c8d2dc; border: 1px solid #1e2a38;
                margin: 4px 8px; padding: 6px; font-family: Consolas; font-size: 10px;
            }
            QTextEdit:focus { border: 1px solid #00d4ff; }
        """)
        lay.addWidget(self.text_input, 1)

        btn_lay = QHBoxLayout()
        btn_lay.setContentsMargins(8, 4, 8, 4)
        
        self.flush_btn = QPushButton("[ FLUSH ]")
        self.flush_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a0808; color: #ff3232; border: 1px solid #ff3232;
                padding: 8px; font-family: Consolas; font-size: 12px; font-weight: bold;
            }
            QPushButton:hover { background-color: #301010; }
        """)
        self.flush_btn.clicked.connect(self._on_flush)
        btn_lay.addWidget(self.flush_btn)

        self.analyze_btn = QPushButton("[ ANALYZE ]")
        self.analyze_btn.setStyleSheet("""
            QPushButton {
                background-color: #0a1a28; color: #00d4ff; border: 1px solid #00d4ff;
                padding: 8px; font-family: Consolas; font-size: 12px; font-weight: bold;
            }
            QPushButton:hover { background-color: #102030; }
            QPushButton:disabled { color: #506478; border-color: #506478; }
        """)
        self.analyze_btn.clicked.connect(self._on_analyze)
        btn_lay.addWidget(self.analyze_btn, 1)

        lay.addLayout(btn_lay)

        self.status_label = QLabel("  READY")
        self.status_label.setStyleSheet("color: #00ff41; font-size: 9px; padding: 4px 8px; font-family: Consolas; border-top: 1px solid #1e2a38;")
        lay.addWidget(self.status_label)

        self.left_tabs = QTabWidget()
        self.left_tabs.setStyleSheet("""
            QTabWidget::pane { border: none; border-top: 1px solid #1e2a38; }
            QTabBar::tab { background-color: #0c1018; color: #506478; padding: 6px 12px; font-family: Consolas; font-size: 10px; border: 1px solid #1e2a38; margin-right: 2px; }
            QTabBar::tab:selected { background-color: #1e2a38; color: #00d4ff; font-weight: bold; border-bottom: none; }
        """)

        # Entity list tab
        self.entity_scroll = QScrollArea()
        self.entity_scroll.setWidgetResizable(True)
        self.entity_scroll.setStyleSheet("border: none; background-color: transparent;")
        self.entity_container = QWidget()
        self.entity_container.setStyleSheet("background-color: transparent;")
        self.entity_layout = QVBoxLayout(self.entity_container)
        self.entity_layout.setContentsMargins(0, 4, 0, 4)
        self.entity_layout.setSpacing(2)
        self.entity_layout.addStretch()
        self.entity_scroll.setWidget(self.entity_container)
        self.left_tabs.addTab(self.entity_scroll, "ENTITIES")

        from PySide6.QtWidgets import QListWidget
        self.history_list = QListWidget()
        self.history_list.setStyleSheet("""
            QListWidget { background-color: transparent; border: none; color: #c8d2dc; font-family: Consolas; font-size: 10px; padding: 4px; }
            QListWidget::item { padding: 8px; border-bottom: 1px solid #1e2a38; }
            QListWidget::item:hover { background-color: #1e2a38; }
        """)
        self.history_list.itemClicked.connect(self._on_history_clicked)
        self.left_tabs.addTab(self.history_list, "HISTORY")

        lay.addWidget(self.left_tabs, 1)

        return panel

    def _build_graph_panel(self):
        panel = QFrame()
        panel.setStyleSheet("background-color: #0c1018;")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        hdr = QLabel("  KNOWLEDGE GRAPH // ENTITY RELATIONSHIP MAP")
        hdr.setStyleSheet("color: #00d4ff; font-size: 12px; font-weight: bold; padding: 6px; background: #0a1020; border-bottom: 1px solid #1e2a38; font-family: Consolas;")
        lay.addWidget(hdr)
        
        # --- Graph Mode Tabs ---
        tab_bar = QFrame()
        tab_bar.setStyleSheet("background-color: #080c14; border-bottom: 1px solid #1e2a38;")
        tab_lay = QHBoxLayout(tab_bar)
        tab_lay.setContentsMargins(8, 4, 8, 4)
        tab_lay.setSpacing(8)
        
        self.btn_complete = QPushButton("COMPLETE")
        self.btn_direct = QPushButton("DIRECT RELATIONS")
        self.btn_indirect = QPushButton("INDIRECT RELATIONS")
        
        self._graph_btns = [self.btn_complete, self.btn_direct, self.btn_indirect]
        
        for btn in self._graph_btns:
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.setFixedHeight(22)
            btn.setStyleSheet("""
                QPushButton {
                    background-color: transparent; color: #506478; border: 1px solid transparent;
                    font-size: 9px; font-family: Consolas; font-weight: bold; padding: 2px 12px;
                }
                QPushButton:hover { color: #00d4ff; }
                QPushButton:checked {
                    color: #00d4ff; border-bottom: 2px solid #00d4ff; background-color: #0c1420;
                }
            """)
            tab_lay.addWidget(btn)
        tab_lay.addStretch()
        lay.addWidget(tab_bar)
        
        self.btn_complete.setChecked(True)
        self.btn_complete.clicked.connect(lambda: self._set_graph_mode("COMPLETE"))
        self.btn_direct.clicked.connect(lambda: self._set_graph_mode("DIRECT"))
        self.btn_indirect.clicked.connect(lambda: self._set_graph_mode("INDIRECT"))

        self.graph_canvas = GraphCanvas(self.store)
        lay.addWidget(self.graph_canvas, 1)

        # --- Collapsible filter bar ---
        self.filter_bar = QFrame()
        self.filter_bar.setStyleSheet("background-color: #060a10; border-top: 1px solid #1e2a38;")
        self.filter_bar.setFixedHeight(0)  # Start collapsed
        self.filter_bar_layout = QHBoxLayout(self.filter_bar)
        self.filter_bar_layout.setContentsMargins(8, 4, 8, 4)
        self.filter_bar_layout.setSpacing(4)
        flbl = QLabel("FILTER:")
        flbl.setStyleSheet("color: #506478; font-size: 9px; font-family: Consolas;")
        self.filter_bar_layout.addWidget(flbl)
        self.filter_bar_layout.addStretch()
        self._filter_buttons: dict[str, QPushButton] = {}
        lay.addWidget(self.filter_bar)

        # Toggle button for the filter bar
        toggle_btn = QPushButton("EDGE FILTERS")
        toggle_btn.setFixedHeight(18)
        toggle_btn.setStyleSheet("""
            QPushButton {
                background-color: #060a10; color: #506478; border: none;
                font-size: 8px; font-family: Consolas; border-top: 1px solid #1e2a38;
            }
            QPushButton:hover { color: #00d4ff; }
        """)
        toggle_btn.clicked.connect(self._toggle_filter_bar)
        lay.addWidget(toggle_btn)

        return panel

    def _set_graph_mode(self, mode: str):
        self.graph_canvas.graph_mode = mode
        self.graph_canvas.update()

    def _toggle_filter_bar(self):
        if self.filter_bar.height() == 0:
            self.filter_bar.setFixedHeight(36)
        else:
            self.filter_bar.setFixedHeight(0)

    def _rebuild_filter_buttons(self):
        """Rebuild filter toggle buttons based on current relationship types in the graph."""
        # Clear old buttons
        for btn in self._filter_buttons.values():
            btn.deleteLater()
        self._filter_buttons.clear()

        # Get all unique relationship types
        rel_types = set()
        for edge in self.store.get_edges():
            rel_types.add(edge.get("relationship_type", "UNKNOWN"))

        hostile = {"HOSTILE_TO", "OPPOSES", "SANCTIONED"}
        allied = {"ALLIED_WITH", "SUPPORTS", "MEMBER_OF", "FUNDS"}

        for rel in sorted(rel_types):
            if rel in hostile:
                on_color, off_color = "#ff3232", "#3a1515"
            elif rel in allied:
                on_color, off_color = "#00ff41", "#153a15"
            else:
                on_color, off_color = "#00d4ff", "#152a3a"

            btn = QPushButton(rel)
            btn.setCheckable(True)
            btn.setChecked(True)  # Start ON
            btn.setFixedHeight(22)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {off_color}; color: {on_color}; border: 1px solid {on_color};
                    font-size: 7px; font-family: Consolas; font-weight: bold; padding: 2px 6px;
                }}
                QPushButton:checked {{
                    background-color: {on_color}; color: #080a0f; border: 1px solid {on_color};
                }}
            """)
            btn.toggled.connect(lambda checked, r=rel: self._on_filter_toggle(r, checked))
            # Insert before the stretch
            self.filter_bar_layout.insertWidget(self.filter_bar_layout.count() - 1, btn)
            self._filter_buttons[rel] = btn

    def _on_filter_toggle(self, rel_type: str, checked: bool):
        if checked:
            self.graph_canvas.hidden_rel_types.discard(rel_type)
        else:
            self.graph_canvas.hidden_rel_types.add(rel_type)
        self.graph_canvas.update()

    def _build_intel_panel(self):
        panel = QFrame()
        panel.setFixedWidth(280)
        panel.setStyleSheet("background-color: #0c1018; border-left: 1px solid #1e2a38;")
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        hdr = QLabel("  EXTRACTED RELATIONSHIPS")
        hdr.setStyleSheet("color: #00d4ff; font-size: 12px; font-weight: bold; padding: 6px; background: #0a1020; border-bottom: 1px solid #1e2a38; font-family: Consolas;")
        lay.addWidget(hdr)

        self.intel_scroll = QScrollArea()
        self.intel_scroll.setWidgetResizable(True)
        self.intel_scroll.setStyleSheet("border: none;")
        self.intel_container = QWidget()
        self.intel_layout = QVBoxLayout(self.intel_container)
        self.intel_layout.setContentsMargins(0, 4, 0, 4)
        self.intel_layout.setSpacing(2)
        self.intel_layout.addStretch()
        self.intel_scroll.setWidget(self.intel_container)
        lay.addWidget(self.intel_scroll, 1)
        return panel

    def _build_status_bar(self):
        bar = QFrame()
        bar.setFixedHeight(24)
        bar.setStyleSheet("background-color: #060810; border-top: 1px solid #1e2a38;")
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(12, 0, 12, 0)
        self.sb_nodes = QLabel("NODES: 0")
        self.sb_nodes.setStyleSheet("color: #00d4ff; font-size: 9px; font-family: Consolas;")
        self.sb_edges = QLabel("EDGES: 0")
        self.sb_edges.setStyleSheet("color: #00d4ff; font-size: 9px; font-family: Consolas;")
        self.sb_status = QLabel("SYSTEM: OPERATIONAL")
        self.sb_status.setStyleSheet("color: #00ff41; font-size: 9px; font-family: Consolas;")
        lay.addWidget(self.sb_nodes)
        lay.addWidget(QLabel("  |  "))
        lay.addWidget(self.sb_edges)
        lay.addStretch()
        lay.addWidget(self.sb_status)
        return bar

    # --- Analysis ---
    def _parse_focus_entity(self, query: str) -> str:
        """Extract the focal entity from the query (e.g. 'impact on India' -> India)."""
        q = query.lower()
        # Pattern: 'impact on X', 'effect on X', 'X perspective'
        import re
        patterns = [
            r'impact on (\w+)', r'effect on (\w+)', r'affect (\w+)',
            r'(\w+) perspective', r'how .* affects? (\w+)',
        ]
        for pat in patterns:
            m = re.search(pat, q)
            if m:
                return m.group(1).capitalize()
        # Fallback: last capitalized word in original query
        words = query.split()
        for w in reversed(words):
            if w[0].isupper() and len(w) > 2:
                return w
        return ""

    def _on_analyze(self):
        text = self.text_input.toPlainText().strip()
        if not text:
            self.status_label.setText("  ERROR: No text to analyze")
            self.status_label.setStyleSheet("color: #ff3232; font-size: 9px; padding: 4px 8px; font-family: Consolas; border-top: 1px solid #1e2a38;")
            return

        # Parse focus entity from query
        self._focus = self._parse_focus_entity(text)

        self.analyze_btn.setEnabled(False)
        self.status_label.setText("  STAGE 1/2: Fetching OSINT...")
        self.status_label.setStyleSheet("color: #ffb000; font-size: 9px; padding: 4px 8px; font-family: Consolas; border-top: 1px solid #1e2a38;")

        thread = Thread(target=self._run_pipeline, args=(text,), daemon=True)
        thread.start()

    def _run_pipeline(self, query: str):
        """Multi-stage pipeline: fetch OSINT -> extract entities -> enrich."""
        try:
            from agents.entity_agent import EntityResolutionAgent
            from agents.ingestion_agent import DataIngestionAgent, RedditAdapter

            # Stage 1: Auto-fetch related news from Reddit
            try:
                ingestion = DataIngestionAgent()
                ingestion.register(RedditAdapter())
                events = ingestion.collect(since_hours=48)

                # Filter events relevant to query keywords
                keywords = [w.lower() for w in query.split() if len(w) > 2]
                relevant = []
                for ev in events:
                    content_lower = ev.content.lower()
                    if any(kw in content_lower for kw in keywords):
                        relevant.append(ev)

                # Combine user query + top relevant news into enriched input
                enriched_text = f"QUERY: {query}\n\n"
                if relevant:
                    enriched_text += "RELATED RECENT NEWS:\n"
                    for ev in relevant[:5]:  # Top 5 relevant articles
                        enriched_text += f"- {ev.content[:200]}\n"
                else:
                    enriched_text += query
            except Exception:
                enriched_text = query

            # Stage 2: Entity extraction with enrichment
            if self.agent is None:
                self.agent = EntityResolutionAgent(self.hf_token)
            knowledge = self.agent.extract(enriched_text)
            self.store.ingest(knowledge, source="pipeline")
            self.signals.finished.emit(
                f"Extracted {len(knowledge.entities)} entities, {len(knowledge.relationships)} relationships"
            )
        except Exception as e:
            self.signals.error.emit(str(e)[:100])

    def _on_analysis_done(self, msg: str):
        self.analyze_btn.setEnabled(True)
        self.status_label.setText(f"  DONE: {msg}")
        self.status_label.setStyleSheet("color: #00ff41; font-size: 9px; padding: 4px 8px; font-family: Consolas; border-top: 1px solid #1e2a38;")

        query = self.text_input.toPlainText().strip()
        if query:
            preview = query.replace('\n', ' ')[:50] + "..."
            # Check if already in history
            existing = [self.history_list.item(i).text() for i in range(self.history_list.count())]
            if preview not in existing:
                from PySide6.QtWidgets import QListWidgetItem
                item = QListWidgetItem(preview)
                item.setData(Qt.ItemDataRole.UserRole, query)
                self.history_list.addItem(item)

        # Set focus entity on graph and force re-layout
        if hasattr(self, '_focus') and self._focus:
            self.graph_canvas.focus_entity = self._focus
            self.graph_canvas.reset_layout()

        self._refresh_panels()

    def _on_analysis_error(self, msg: str):
        self.analyze_btn.setEnabled(True)
        self.status_label.setText(f"  ERROR: {msg}")
        self.status_label.setStyleSheet("color: #ff3232; font-size: 9px; padding: 4px 8px; font-family: Consolas; border-top: 1px solid #1e2a38;")

    # --- Behavioral Profiling ---
    def _trigger_behavioral_profile(self, node):
        self._behavior_dialog = BehavioralProfileDialog(self)
        self._behavior_dialog.show()
        
        # Get full context text
        context_text = self.text_input.toPlainText().strip()
        
        from core.schemas import Entity, EntityType
        ent_type = EntityType.COUNTRY if node.get("type") == "Country" else EntityType.PERSON
        ent = Entity(name=node["name"], type=ent_type)
        
        thread = Thread(target=self._run_behavioral_agent, args=(ent, context_text), daemon=True)
        thread.start()

    def _run_behavioral_agent(self, entity, context):
        try:
            from agents.behavioral_agent import BehavioralAnalysisAgent
            if self.behavioral_agent is None:
                self.behavioral_agent = BehavioralAnalysisAgent(self.hf_token)
            profile = self.behavioral_agent.profile(entity, context)
            self.signals.behavioral_finished.emit(profile)
        except Exception as e:
            self.signals.behavioral_error.emit(str(e))

    def _on_behavioral_done(self, profile):
        if hasattr(self, '_behavior_dialog') and self._behavior_dialog.isVisible():
            self._behavior_dialog.set_profile(profile)

    def _on_behavioral_error(self, err: str):
        if hasattr(self, '_behavior_dialog') and self._behavior_dialog.isVisible():
            self._behavior_dialog.set_error(err)

    # --- Impact Assessment ---
    def _trigger_impact_assessment(self, node):
        self._impact_dialog = ImpactAssessmentDialog(self)
        self._impact_dialog.show()
        
        context_text = self.text_input.toPlainText().strip()
        
        from core.schemas import Entity, EntityType
        try:
            ent_type = EntityType(node.get("type"))
        except ValueError:
            ent_type = EntityType.ORGANIZATION
            
        ent = Entity(name=node["name"], type=ent_type)
        
        thread = Thread(target=self._run_impact_agent, args=(ent, context_text), daemon=True)
        thread.start()

    def _run_impact_agent(self, entity, context):
        try:
            from agents.impact_agent import ImpactAssessmentAgent
            if self.impact_agent is None:
                self.impact_agent = ImpactAssessmentAgent(self.hf_token)
            assessment = self.impact_agent.assess(entity, context)
            self.signals.impact_finished.emit(assessment)
        except Exception as e:
            self.signals.impact_error.emit(str(e))

    def _on_impact_done(self, assessment):
        if hasattr(self, '_impact_dialog') and self._impact_dialog.isVisible():
            self._impact_dialog.set_assessment(assessment)

    def _on_impact_error(self, err: str):
        if hasattr(self, '_impact_dialog') and self._impact_dialog.isVisible():
            self._impact_dialog.set_error(err)

    def _on_history_clicked(self, item):
        self.text_input.setText(item.data(Qt.ItemDataRole.UserRole))

    def _on_flush(self):
        from core.knowledge_store import KnowledgeStore
        self.text_input.clear()
        self.store = KnowledgeStore()
        self._focus = ""
        self._intel_entries = []
        
        # Reset graph canvas
        self.graph_canvas.store = self.store
        self.graph_canvas.set_focus_entity("")
        self.graph_canvas.hidden_rel_types.clear()
        self.graph_canvas.reset_layout()
        
        # Refresh all panels (clears list views and status)
        self._refresh_panels()
        
        self.status_label.setText("  SESSION FLUSHED - READY FOR NEW ANALYSIS")
        self.status_label.setStyleSheet("color: #00ff41; font-size: 9px; padding: 4px 8px; font-family: Consolas; border-top: 1px solid #1e2a38;")

    def _refresh_panels(self):
        """Update entity list, intel panel, filter buttons, and status bar from the store."""
        # Rebuild filter toggle buttons for new relationship types
        self._rebuild_filter_buttons()

        # Update status bar
        self.sb_nodes.setText(f"NODES: {self.store.node_count}")
        self.sb_edges.setText(f"EDGES: {self.store.edge_count}")

        # Rebuild entity list
        while self.entity_layout.count() > 1:
            item = self.entity_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        type_colors = {"Country": "#00d4ff", "Person": "#ffb000", "Organization": "#00ff41", "Event": "#ff3232"}
        for node in self.store.get_nodes():
            card = QFrame()
            card.setFixedHeight(36)
            card.setStyleSheet("background-color: #0f1520; border: 1px solid #1e2a38; margin: 1px 4px;")
            cl = QHBoxLayout(card)
            cl.setContentsMargins(6, 2, 6, 2)
            tc = type_colors.get(node.get("type", ""), "#506478")
            dot = QLabel("[" + node.get("type", "?")[0] + "]")
            dot.setStyleSheet(f"color: {tc}; font-size: 9px; font-family: Consolas; font-weight: bold;")
            dot.setFixedWidth(22)
            cl.addWidget(dot)
            nm = QLabel(node["name"])
            nm.setStyleSheet("color: #c8d2dc; font-size: 10px; font-family: Consolas;")
            cl.addWidget(nm, 1)
            
            if node.get("type") in ("Person", "Country"):
                btn_prof = QPushButton("PROFILE")
                btn_prof.setCursor(Qt.CursorShape.PointingHandCursor)
                btn_prof.setStyleSheet("""
                    QPushButton { background-color: #1e2a38; color: #00d4ff; border: none; font-size: 7px; padding: 2px 6px; font-weight: bold; border-radius: 2px; }
                    QPushButton:hover { background-color: #00d4ff; color: #080a0f; }
                """)
                # lambda capturing node explicitly
                btn_prof.clicked.connect(lambda checked, n=node: self._trigger_behavioral_profile(n))
                cl.addWidget(btn_prof)

            btn_imp = QPushButton("IMPACT")
            btn_imp.setCursor(Qt.CursorShape.PointingHandCursor)
            btn_imp.setStyleSheet("""
                QPushButton { background-color: #1e2a38; color: #ffb000; border: none; font-size: 7px; padding: 2px 6px; font-weight: bold; border-radius: 2px; }
                QPushButton:hover { background-color: #ffb000; color: #080a0f; }
            """)
            btn_imp.clicked.connect(lambda checked, n=node: self._trigger_impact_assessment(n))
            cl.addWidget(btn_imp)

            self.entity_layout.insertWidget(self.entity_layout.count() - 1, card)

        # Rebuild relationship panel
        while self.intel_layout.count() > 1:
            item = self.intel_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        hostile_types = {"HOSTILE_TO", "OPPOSES", "SANCTIONED"}
        support_types = {"ALLIED_WITH", "SUPPORTS", "MEMBER_OF", "MET_WITH"}
        for edge in self.store.get_edges():
            card = QFrame()
            card.setStyleSheet("background-color: #0f1520; border: 1px solid #1e2a38; margin: 1px 4px;")
            el = QVBoxLayout(card)
            el.setContentsMargins(6, 4, 6, 4)
            el.setSpacing(2)

            rel_type = edge.get("relationship_type", "UNKNOWN")
            if rel_type in hostile_types:
                badge_color, badge_bg = "#ff3232", "#1a0808"
            elif rel_type in support_types:
                badge_color, badge_bg = "#00ff41", "#081a08"
            else:
                badge_color, badge_bg = "#00d4ff", "#081218"

            top = QHBoxLayout()
            badge = QLabel(f" {rel_type} ")
            badge.setStyleSheet(f"color: {badge_color}; background: {badge_bg}; border: 1px solid {badge_color}; font-size: 7px; font-weight: bold; padding: 1px 3px; font-family: Consolas;")
            badge.setFixedHeight(14)
            top.addWidget(badge)
            conf = edge.get("confidence", 0)
            conf_lbl = QLabel(f"{conf:.0%}")
            conf_lbl.setStyleSheet(f"color: {badge_color}; font-size: 8px; font-family: Consolas;")
            top.addStretch()
            top.addWidget(conf_lbl)
            el.addLayout(top)

            rel_text = QLabel(f"{edge['source']} --> {edge['target']}")
            rel_text.setStyleSheet("color: #c8d2dc; font-size: 9px; font-family: Consolas;")
            el.addWidget(rel_text)

            ev = edge.get("evidence", "")
            if ev:
                ev_safe = ev[:80].encode('ascii', errors='replace').decode('ascii')
                ev_lbl = QLabel(f'Evidence: "{ev_safe}"')
                ev_lbl.setWordWrap(True)
                ev_lbl.setStyleSheet("color: #506478; font-size: 8px; font-family: Consolas;")
                el.addWidget(ev_lbl)
                
            cause = edge.get("cause", "")
            if cause:
                cause_safe = cause[:150].encode('ascii', errors='replace').decode('ascii')
                cause_lbl = QLabel(f'Cause: {cause_safe}')
                cause_lbl.setWordWrap(True)
                cause_lbl.setStyleSheet("color: #7b8fa3; font-size: 8px; font-family: Consolas;")
                el.addWidget(cause_lbl)
                
            impact = edge.get("impact", "")
            if impact:
                impact_safe = impact[:150].encode('ascii', errors='replace').decode('ascii')
                impact_lbl = QLabel(f'Impact: {impact_safe}')
                impact_lbl.setWordWrap(True)
                impact_lbl.setStyleSheet("color: #ffb000; font-size: 8px; font-family: Consolas;")
                el.addWidget(impact_lbl)

            self.intel_layout.insertWidget(self.intel_layout.count() - 1, card)

    def _stylesheet(self):
        return """
            QMainWindow { background-color: #080a0f; }
            QWidget { background-color: transparent; color: #c8d2dc; font-family: Consolas; font-size: 11px; }
            QScrollBar:vertical { background: #0c1018; width: 6px; border: none; }
            QScrollBar::handle:vertical { background: #1e2a38; min-height: 30px; }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
        """


# --- ENTRY POINT ---
def main():
    from dotenv import load_dotenv
    load_dotenv()

    hf_token = os.getenv("HF_TOKEN", "")
    if not hf_token or "your_" in hf_token:
        print("[ERROR] Set HF_TOKEN in your .env file")
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setStyle("Fusion")

    store = KnowledgeStore()
    window = GICAPDashboard(store, hf_token)
    window.showMaximized()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
