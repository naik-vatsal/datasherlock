"""
docs/_build_pdf.py
Generates docs/technical_report.pdf using ReportLab.
Run: venv/Scripts/python.exe docs/_build_pdf.py
"""

from pathlib import Path
from datetime import date

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
from reportlab.platypus import (
    BaseDocTemplate, Frame, PageTemplate, Paragraph, Spacer,
    Table, TableStyle, HRFlowable, PageBreak, KeepTogether,
    NextPageTemplate,
)
from reportlab.platypus.flowables import Flowable

# ── Output path ───────────────────────────────────────────────────────────────
OUT = Path(__file__).parent / "technical_report.pdf"

# ── Colour palette ────────────────────────────────────────────────────────────
NAVY      = colors.HexColor("#1e3a8a")
BLUE      = colors.HexColor("#1d4ed8")
BLUE_LT   = colors.HexColor("#dbeafe")
BLUE_MID  = colors.HexColor("#93c5fd")
GREEN     = colors.HexColor("#059669")
GREEN_LT  = colors.HexColor("#d1fae5")
ORANGE    = colors.HexColor("#ea580c")
ORANGE_LT = colors.HexColor("#ffedd5")
PURPLE    = colors.HexColor("#6d28d9")
PURPLE_LT = colors.HexColor("#ede9fe")
SLATE     = colors.HexColor("#475569")
SLATE_LT  = colors.HexColor("#f1f5f9")
WHITE     = colors.white
BLACK     = colors.HexColor("#0f172a")
RULE      = colors.HexColor("#e2e8f0")

W, H = A4   # 595.27 x 841.89 pts
ML = MR = 2.2 * cm
MT = 2.0 * cm
MB = 2.2 * cm

# ── Styles ────────────────────────────────────────────────────────────────────
base = getSampleStyleSheet()

def S(name, **kw):
    """Clone base['Normal'] with overrides."""
    s = ParagraphStyle(name, parent=base["Normal"], **kw)
    return s

COVER_TITLE = S("CoverTitle",
    fontSize=28, leading=36, textColor=WHITE,
    fontName="Helvetica-Bold", alignment=TA_CENTER)
COVER_SUB = S("CoverSub",
    fontSize=14, leading=20, textColor=BLUE_MID,
    fontName="Helvetica", alignment=TA_CENTER)
COVER_DATE = S("CoverDate",
    fontSize=11, leading=16, textColor=BLUE_MID,
    fontName="Helvetica", alignment=TA_CENTER)

H1 = S("H1",
    fontSize=17, leading=22, textColor=NAVY,
    fontName="Helvetica-Bold", spaceBefore=14, spaceAfter=6)
H2 = S("H2",
    fontSize=13, leading=18, textColor=BLUE,
    fontName="Helvetica-Bold", spaceBefore=10, spaceAfter=4)
BODY = S("Body",
    fontSize=10, leading=15, textColor=BLACK,
    fontName="Helvetica", alignment=TA_JUSTIFY, spaceAfter=5)
BULLET = S("Bullet",
    fontSize=10, leading=14, textColor=BLACK,
    fontName="Helvetica", leftIndent=16, spaceAfter=3,
    bulletIndent=4)
CODE = S("Code",
    fontSize=8.5, leading=13, textColor=colors.HexColor("#1e293b"),
    fontName="Courier", backColor=SLATE_LT, leftIndent=12,
    rightIndent=12, spaceBefore=4, spaceAfter=4)
CAPTION = S("Caption",
    fontSize=8.5, leading=12, textColor=SLATE,
    fontName="Helvetica-Oblique", alignment=TA_CENTER, spaceAfter=6)
LABEL = S("Label",
    fontSize=9, leading=12, textColor=SLATE,
    fontName="Helvetica-Bold")

def h1(text): return Paragraph(text, H1)
def h2(text): return Paragraph(text, H2)
def p(text):  return Paragraph(text, BODY)
def bl(text): return Paragraph(f"• &nbsp;{text}", BULLET)
def sp(n=6):  return Spacer(1, n)
def rule():   return HRFlowable(width="100%", thickness=1, color=RULE,
                                spaceAfter=6, spaceBefore=6)
def code(text): return Paragraph(text, CODE)

# ── Colored box helper ────────────────────────────────────────────────────────
class ColorBox(Flowable):
    """A full-width rounded rectangle background with a single Paragraph inside."""
    def __init__(self, para, bg, border=None, pad=8, radius=6):
        super().__init__()
        self.para  = para
        self.bg    = bg
        self.border= border
        self.pad   = pad
        self.radius= radius
        self._w    = 0

    def wrap(self, availW, availH):
        self._w = availW
        p_w, p_h = self.para.wrap(availW - 2 * self.pad, availH)
        self._h   = p_h + 2 * self.pad
        return availW, self._h

    def draw(self):
        c = self.canv
        c.saveState()
        c.setFillColor(self.bg)
        if self.border:
            c.setStrokeColor(self.border)
            c.setLineWidth(0.8)
        else:
            c.setStrokeColor(self.bg)
            c.setLineWidth(0)
        c.roundRect(0, 0, self._w, self._h,
                    self.radius, stroke=bool(self.border), fill=1)
        c.restoreState()
        self.para.drawOn(c, self.pad, self.pad)


# ── Page templates ────────────────────────────────────────────────────────────
def _cover_bg(canvas, doc):
    canvas.saveState()
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, W, H, stroke=0, fill=1)
    # top accent bar
    canvas.setFillColor(BLUE)
    canvas.rect(0, H - 1.2 * cm, W, 1.2 * cm, stroke=0, fill=1)
    # bottom accent bar
    canvas.setFillColor(BLUE)
    canvas.rect(0, 0, W, 0.9 * cm, stroke=0, fill=1)
    canvas.restoreState()

def _body_bg(canvas, doc):
    """Header + footer on content pages."""
    canvas.saveState()
    # header line
    canvas.setFillColor(NAVY)
    canvas.rect(0, H - 1.0 * cm, W, 1.0 * cm, stroke=0, fill=1)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(WHITE)
    canvas.drawString(ML, H - 0.62 * cm, "DataSherlock — Technical Report")
    canvas.drawRightString(W - MR, H - 0.62 * cm, "NEU IS Assignment")

    # footer line
    canvas.setFillColor(SLATE_LT)
    canvas.rect(0, 0, W, 0.9 * cm, stroke=0, fill=1)
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(SLATE)
    canvas.drawString(ML, 0.32 * cm, f"Generated {date.today().strftime('%B %d, %Y')}")
    canvas.drawCentredString(W / 2, 0.32 * cm, "CONFIDENTIAL — For academic use only")
    canvas.drawRightString(W - MR, 0.32 * cm, f"Page {doc.page}")
    canvas.restoreState()

def make_doc(path):
    doc = BaseDocTemplate(
        str(path),
        pagesize=A4,
        leftMargin=ML, rightMargin=MR,
        topMargin=MT + 1.0 * cm,   # extra for header bar
        bottomMargin=MB + 0.9 * cm,
        title="DataSherlock Technical Report",
        author="DataSherlock",
        subject="Multi-Agent Data Analysis System",
    )
    content_frame = Frame(
        ML, MB + 0.9 * cm,
        W - ML - MR, H - MT - MB - 1.9 * cm,
        id="content",
    )
    cover_frame = Frame(
        ML, MB + 0.9 * cm,
        W - ML - MR, H - 2.1 * cm,
        id="cover",
    )
    doc.addPageTemplates([
        PageTemplate(id="Cover",   frames=[cover_frame], onPage=_cover_bg),
        PageTemplate(id="Content", frames=[content_frame], onPage=_body_bg),
    ])
    return doc


# ── Table helper ─────────────────────────────────────────────────────────────
def make_table(headers, rows, col_widths, header_bg=NAVY, stripe=BLUE_LT):
    cell_style = ParagraphStyle("tc", fontName="Helvetica",
                                fontSize=9, leading=12, textColor=BLACK)
    hdr_style  = ParagraphStyle("th", fontName="Helvetica-Bold",
                                fontSize=9, leading=12, textColor=WHITE)

    data = [[Paragraph(h, hdr_style) for h in headers]]
    for row in rows:
        data.append([Paragraph(str(c), cell_style) for c in row])

    t = Table(data, colWidths=col_widths, repeatRows=1)
    style_cmds = [
        ("BACKGROUND",  (0, 0), (-1, 0),  header_bg),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [WHITE, stripe]),
        ("GRID",        (0, 0), (-1, -1),  0.5, RULE),
        ("VALIGN",      (0, 0), (-1, -1),  "MIDDLE"),
        ("TOPPADDING",  (0, 0), (-1, -1),  5),
        ("BOTTOMPADDING",(0,0), (-1, -1),  5),
        ("LEFTPADDING", (0, 0), (-1, -1),  6),
        ("RIGHTPADDING",(0, 0), (-1, -1),  6),
        ("ROUNDEDCORNERS", [4]),
    ]
    t.setStyle(TableStyle(style_cmds))
    return t


# ── Section-number prefix ─────────────────────────────────────────────────────
def section(num, title):
    label = Paragraph(
        f'<font color="#ea580c"><b>{num}.</b></font> &nbsp;{title}', H1)
    return [sp(4), label, sp(2),
            HRFlowable(width="100%", thickness=2, color=ORANGE,
                       spaceAfter=8, spaceBefore=0)]

# ─────────────────────────────────────────────────────────────────────────────
#  BUILD CONTENT
# ─────────────────────────────────────────────────────────────────────────────
def build_story():
    story = []

    # ══════════════════════════════════════════════════════════════════════════
    #  COVER PAGE
    # ══════════════════════════════════════════════════════════════════════════
    story.append(Spacer(1, 5.5 * cm))
    story.append(Paragraph("DataSherlock", COVER_TITLE))
    story.append(Spacer(1, 0.5 * cm))
    story.append(Paragraph("Multi-Agent Data Analysis System", COVER_SUB))
    story.append(Spacer(1, 0.35 * cm))
    story.append(Paragraph("Technical Report", COVER_SUB))
    story.append(Spacer(1, 1.8 * cm))

    # divider rule (white)
    story.append(HRFlowable(width="60%", thickness=1.5,
                            color=BLUE_MID, hAlign="CENTER",
                            spaceAfter=1.6 * cm, spaceBefore=0))

    story.append(Paragraph("NEU IS Assignment — Building Agentic Systems", COVER_DATE))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph(date.today().strftime("%B %d, %Y"), COVER_DATE))
    story.append(Spacer(1, 3.2 * cm))

    meta_style = S("meta", fontSize=9.5, leading=14, textColor=BLUE_MID,
                   fontName="Helvetica", alignment=TA_CENTER)
    story.append(Paragraph("CrewAI · Claude claude-sonnet-4-6 · Python 3.13", meta_style))
    story.append(Spacer(1, 0.3 * cm))
    story.append(Paragraph("ReportLab-generated PDF — 7 sections · 6+ pages", meta_style))

    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    #  TABLE OF CONTENTS  (manual)
    # ══════════════════════════════════════════════════════════════════════════
    toc_style = S("toc", fontSize=10.5, leading=18, textColor=BLACK,
                  fontName="Helvetica")
    toc_num   = S("tocn", fontSize=10.5, leading=18, textColor=SLATE,
                  fontName="Helvetica-Bold")

    story.append(h1("Table of Contents"))
    story.append(rule())
    toc_items = [
        ("1.", "System Architecture Overview"),
        ("2.", "Agent Roles and Responsibilities"),
        ("3.", "Tool Integration and Functionality"),
        ("4.", "Custom Tool Deep Dive: AnomalyDetectorTool"),
        ("5.", "Challenges and Solutions"),
        ("6.", "RL Feedback Loop Design"),
        ("7.", "Limitations and Future Work"),
    ]
    for num, title in toc_items:
        row = Table(
            [[Paragraph(num, toc_num), Paragraph(title, toc_style)]],
            colWidths=[1.0 * cm, W - ML - MR - 1.0 * cm],
        )
        row.setStyle(TableStyle([
            ("VALIGN",       (0,0), (-1,-1), "MIDDLE"),
            ("LEFTPADDING",  (0,0), (-1,-1), 0),
            ("RIGHTPADDING", (0,0), (-1,-1), 0),
            ("TOPPADDING",   (0,0), (-1,-1), 2),
            ("BOTTOMPADDING",(0,0), (-1,-1), 2),
            ("LINEBELOW",    (0,0), (-1,-1), 0.4, RULE),
        ]))
        story.append(row)

    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    #  SECTION 1 — SYSTEM ARCHITECTURE OVERVIEW
    # ══════════════════════════════════════════════════════════════════════════
    story += section("1", "System Architecture Overview")

    story.append(p(
        "DataSherlock is a four-agent sequential pipeline built on the CrewAI framework "
        "and powered by Anthropic's Claude claude-sonnet-4-6 model (temperature 0.2). "
        "The system accepts any CSV file as input and produces a professional business-intelligence "
        "report plus a scored RL feedback log without requiring any OpenAI API keys."
    ))
    story.append(sp(4))

    story.append(h2("1.1  Four-Agent Sequential Pipeline"))
    story.append(p(
        "Tasks execute in strict order: <b>Data Cleaning → Statistical Analysis → "
        "Report Generation → Orchestration Summary</b>. Each stage is handled by a "
        "dedicated specialist agent so that responsibilities never overlap and outputs "
        "remain consistent and auditable."
    ))
    for item in [
        "<b>Data Analysis Controller</b> — top-level orchestrator. Issues delegation instructions "
        "and writes the final orchestration summary. Carries <i>allow_delegation=True</i>.",
        "<b>Data Cleaner</b> — inspects the CSV for missing values, type inconsistencies, "
        "duplicate rows, and statistical outliers. Produces a structured quality report.",
        "<b>Statistical Analyst</b> — receives the quality report as context, then computes "
        "descriptive statistics, revenue breakdowns, trend lines, return-rate tables, and "
        "identifies the top three findings.",
        "<b>Insight Reporter</b> — synthesizes both upstream outputs into a seven-section "
        "markdown report written directly as its final answer (no tool calls required).",
    ]:
        story.append(bl(item))
    story.append(sp(4))

    story.append(h2("1.2  allow_delegation Design Decision"))
    story.append(p(
        "The Controller is the only agent with <b>allow_delegation=True</b>. This mirrors "
        "a real-world management structure: one coordinator dispatches work, "
        "and specialists focus exclusively on execution. Setting allow_delegation=False "
        "on specialist agents prevents recursive sub-delegation loops that waste tokens "
        "and can produce unpredictable outputs."
    ))
    story.append(sp(4))

    story.append(h2("1.3  Task Context Chaining"))
    story.append(p(
        "CrewAI's <code>context=</code> parameter on each Task object passes the raw output "
        "of nominated upstream tasks into the current agent's prompt. This is the primary "
        "mechanism through which agents share state:"
    ))
    for item in [
        "Task 1 (cleaning) has no context — it reads the CSV directly.",
        "Task 2 (analysis) receives <code>context=[task_1]</code>.",
        "Task 3 (report) receives <code>context=[task_1, task_2]</code>.",
        "Task 4 (orchestration) receives <code>context=[task_1, task_2, task_3]</code>.",
    ]:
        story.append(bl(item))
    story.append(sp(4))

    story.append(h2("1.4  Why memory=False"))
    story.append(ColorBox(
        Paragraph(
            "<b>Design Note:</b>  CrewAI's unified long-term memory backend calls "
            "<i>gpt-4o-mini</i> for embedding storage and retrieval, which requires "
            "<code>OPENAI_API_KEY</code>. Because DataSherlock is an Anthropic-only "
            "deployment, <code>memory=False</code> is set at both Crew and Agent level. "
            "Context continuity across tasks is achieved entirely through the "
            "<code>context=</code> chain described above — no information is lost.",
            BODY),
        bg=BLUE_LT, border=BLUE_MID, pad=10
    ))
    story.append(sp(8))
    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    #  SECTION 2 — AGENT ROLES
    # ══════════════════════════════════════════════════════════════════════════
    story += section("2", "Agent Roles and Responsibilities")

    story.append(p(
        "The table below summarises every agent's configuration as defined in "
        "<code>src/agents.py</code>. All four are instantiated by "
        "<code>build_agents(csv_path)</code> and share the same Claude LLM instance."
    ))
    story.append(sp(6))

    agent_headers = ["Agent", "Primary Role", "Tools Assigned", "allow_delegation", "memory"]
    agent_rows = [
        ["Data Analysis\nController",
         "Orchestrates workflow;\nwrites orchestration summary",
         "None (orchestrates\nvia delegation only)",
         "True", "False"],
        ["Data Cleaner",
         "CSV quality assessment:\nmissing values, types,\nduplicates, outliers",
         "FileReadTool\nDirectCSVTool\nAnomalyDetectorTool",
         "False", "False"],
        ["Statistical\nAnalyst",
         "Descriptive stats, revenue\nbreakdowns, trends,\ncorrelation analysis",
         "FileReadTool\nDirectCSVTool",
         "False", "False"],
        ["Insight\nReporter",
         "Synthesize findings into\n7-section markdown report;\nno tool calls needed",
         "None (output_file on\nTask captures answer)",
         "False", "False"],
    ]
    col_w = [(W - ML - MR) / 5] * 5
    story.append(make_table(agent_headers, agent_rows, col_w))
    story.append(sp(10))

    story.append(h2("2.1  Controller Agent"))
    story.append(p(
        "The Controller carries <code>allow_delegation=True</code> and an empty tool list. "
        "Its role is purely managerial: it reads the problem statement, breaks it into "
        "sub-tasks, and routes each sub-task to the appropriate specialist. It then collects "
        "the outputs and writes a 200–300 word orchestration summary confirming completion, "
        "noting any pipeline issues, and suggesting improvements for future runs."
    ))

    story.append(h2("2.2  Data Cleaner Agent"))
    story.append(p(
        "Equipped with three tools, the cleaner agent first reads the raw CSV with "
        "<b>FileReadTool</b>, then inspects specific columns and aggregates with "
        "<b>DirectCSVTool</b>, and finally runs <b>AnomalyDetectorTool</b> with "
        "<code>column='all'</code> to flag statistical outliers. Its output is a "
        "structured report containing dataset shape, per-column missing-value counts, "
        "duplicate row count, a ranked anomaly table, and recommended cleaning actions."
    ))

    story.append(h2("2.3  Statistical Analyst Agent"))
    story.append(p(
        "Receives the cleaning report as context. Uses <b>DirectCSVTool</b> to slice "
        "the data by region and product, compute group-level aggregations, and extract "
        "time-series trends. Delivers a comprehensive analysis including full descriptive "
        "statistics, revenue breakdown tables, return-rate ratios, customer profile stats, "
        "and the three most statistically significant findings."
    ))

    story.append(h2("2.4  Insight Reporter Agent"))
    story.append(p(
        "Has no tools assigned. It receives both upstream outputs as context and writes "
        "the complete report as its <i>final answer</i> — a design choice that avoids "
        "the content-truncation bug found in <b>FileWriterTool</b> on large outputs. "
        "The report is captured via <code>output_file='outputs/final_report.md'</code> "
        "set on the Task object, which CrewAI writes to disk automatically."
    ))
    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    #  SECTION 3 — TOOL INTEGRATION
    # ══════════════════════════════════════════════════════════════════════════
    story += section("3", "Tool Integration and Functionality")

    story.append(p(
        "DataSherlock uses two built-in CrewAI tools and one custom-built tool. "
        "All tools inherit from <code>crewai.tools.BaseTool</code> and expose "
        "Pydantic input schemas for type-safe argument passing."
    ))
    story.append(sp(4))

    story.append(h2("3.1  FileReadTool  (built-in)"))
    story.append(p(
        "Provided by the <code>crewai-tools</code> package. Accepts a file path and "
        "returns the full file contents as a string. Used by the Data Cleaner and "
        "Statistical Analyst to inspect the raw CSV before applying any pandas operations. "
        "No additional configuration required."
    ))
    story.append(sp(4))

    story.append(h2("3.2  DirectCSVTool  (built-in replacement)"))
    story.append(ColorBox(
        Paragraph(
            "<b>Why not CSVSearchTool?</b>  The default CrewAI CSVSearchTool uses "
            "FAISS vector embeddings via OpenAI's embedding API. Because DataSherlock "
            "is an Anthropic-only deployment, <b>DirectCSVTool</b> was written as a "
            "pure-pandas replacement that leverages Claude's 200k-token context window "
            "to reason over CSV data directly — no vector store or embeddings needed.",
            BODY),
        bg=ORANGE_LT, border=ORANGE, pad=10
    ))
    story.append(sp(6))
    story.append(p(
        "DirectCSVTool accepts a plain-English <code>query</code> string and dispatches "
        "to one of several pandas operations via keyword matching:"
    ))
    tool_headers = ["Query Keyword", "Operation", "Returns"]
    tool_rows = [
        ["columns / schema / structure", "df.dtypes + df.head(1)", "Column names, types, sample row"],
        ["describe / statistics / summary", "df.describe(include='all')", "Full descriptive statistics"],
        ["missing / null / nan", "df.isnull().sum()", "Per-column missing count + %"],
        ["duplicate", "df.duplicated().sum()", "Count of exact duplicate rows"],
        ["first / head / preview", "df.head(n)", "First n rows as string"],
        ["group / by region / by product", "df.groupby().sum/mean/count", "Aggregated group table"],
        ["where / filter / greater / less", "df[df[col] op threshold]", "Filtered row subset"],
        ["correlation / corr", "df.corr().round(3)", "Numeric correlation matrix"],
        ["value count / unique", "df[col].value_counts()", "Frequency distribution"],
        ["(fallback)", "shape + dtypes + head(5) + describe()", "Full dataset overview"],
    ]
    col_w2 = [5.5 * cm, 5.5 * cm, (W - ML - MR - 11 * cm)]
    story.append(make_table(tool_headers, tool_rows, col_w2, stripe=GREEN_LT))
    story.append(sp(4))
    story.append(p(
        "The <code>csv_path</code> is bound at construction time so agents only need to "
        "pass a query string — they never need to know or repeat the file path. "
        "Results are capped at <code>max_rows=50</code> by default to stay within "
        "the LLM's effective reasoning window."
    ))
    story.append(sp(4))

    story.append(h2("3.3  AnomalyDetectorTool  (custom)"))
    story.append(p(
        "A fully custom <code>BaseTool</code> subclass defined in "
        "<code>src/tools/anomaly_detector.py</code>. Full details are covered in "
        "Section 4. In brief: it applies Z-score and IQR outlier detection to every "
        "numeric column in the CSV and returns a JSON report capped at 50 anomalies "
        "to respect LLM context limits."
    ))
    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    #  SECTION 4 — ANOMALY DETECTOR DEEP DIVE
    # ══════════════════════════════════════════════════════════════════════════
    story += section("4", "Custom Tool Deep Dive: AnomalyDetectorTool")

    story.append(p(
        "AnomalyDetectorTool is the sole custom tool in the pipeline. It enriches the "
        "data-cleaning stage with statistically rigorous outlier detection that rule-based "
        "inspection alone cannot provide."
    ))
    story.append(sp(4))

    story.append(h2("4.1  Pydantic Input Schema"))
    story.append(p(
        "All tool arguments are validated through <code>AnomalyDetectorInput</code>:"
    ))
    for line in [
        "<code>csv_path: str</code> — absolute or relative path to the CSV file.",
        "<code>column: str = 'all'</code> — column name to analyze, or <i>'all'</i> "
        "for every numeric column.",
        "<code>zscore_threshold: float = 2.5</code> — Z-score cutoff; values beyond "
        "this are flagged.",
    ]:
        story.append(bl(line))
    story.append(sp(4))

    story.append(h2("4.2  Z-Score Method"))
    story.append(p(
        "For each numeric column the tool computes the population mean (μ) and standard "
        "deviation (σ) over non-null values. A data point <i>x</i> is flagged when:"
    ))
    story.append(ColorBox(
        Paragraph("|z| = |(x − μ) / σ|  >  zscore_threshold  (default 2.5)", CODE),
        bg=SLATE_LT, border=RULE, pad=8
    ))
    story.append(sp(4))
    story.append(p(
        "Severity is promoted to <b>HIGH</b> when |z| > <i>zscore_threshold × 1.5</i> "
        "(i.e. > 3.75 with the default threshold); otherwise it is <b>MEDIUM</b>. "
        "This two-tier classification lets the Data Cleaner agent prioritise which "
        "anomalies to report first."
    ))
    story.append(sp(4))

    story.append(h2("4.3  IQR Method"))
    story.append(p(
        "Independently of Z-score, each value is tested against the Interquartile Range fence:"
    ))
    story.append(ColorBox(
        Paragraph(
            "lower_fence = Q1 − 1.5 × IQR\n"
            "upper_fence = Q3 + 1.5 × IQR\n"
            "flag if  x < lower_fence  OR  x > upper_fence",
            CODE),
        bg=SLATE_LT, border=RULE, pad=8
    ))
    story.append(sp(4))
    story.append(p(
        "The IQR method is distribution-agnostic and robust to heavy tails, making it "
        "complementary to Z-score (which assumes approximate normality). A value can be "
        "flagged by either or both methods; the anomaly_type field records which methods "
        "fired (e.g. <i>'z-score=7.14 + iqr_outlier'</i>)."
    ))
    story.append(sp(4))

    story.append(h2("4.4  Missing Value Handling"))
    story.append(p(
        "Null rows are not skipped — they are recorded as anomalies with "
        "<code>anomaly_type='missing_value'</code> and <code>severity='medium'</code>. "
        "This ensures the cleaner agent receives a complete picture of data quality "
        "issues in a single tool call."
    ))
    story.append(sp(4))

    story.append(h2("4.5  Proven Results on sales_data.csv"))
    story.append(ColorBox(
        Paragraph(
            "<b>Row 52</b> — units_sold = 1500 &nbsp;→&nbsp; "
            "z-score = 7.14 (HIGH severity, IQR outlier confirmed)\n"
            "<b>Row 55</b> — units_sold = NULL &nbsp;→&nbsp; "
            "missing_value flagged (MEDIUM severity)",
            BODY),
        bg=GREEN_LT, border=GREEN, pad=10
    ))
    story.append(sp(4))

    story.append(h2("4.6  Output Format"))
    story.append(p(
        "The tool returns a JSON string with four top-level keys:"
    ))
    for item in [
        "<code>total_anomalies_found</code> — integer count across all columns.",
        "<code>columns_analyzed</code> — list of column names that were inspected.",
        "<code>summary_by_column</code> — dict mapping each column to totals, mean, std, IQR range.",
        "<code>anomalies</code> — list of up to 50 anomaly dicts, each with row, column, "
        "value, anomaly_type, severity, mean, and std fields.",
    ]:
        story.append(bl(item))
    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    #  SECTION 5 — CHALLENGES AND SOLUTIONS
    # ══════════════════════════════════════════════════════════════════════════
    story += section("5", "Challenges and Solutions")

    story.append(p(
        "Building a production-quality multi-agent system on a non-OpenAI LLM stack "
        "surfaces several integration challenges not covered in the standard CrewAI "
        "documentation. Each issue and its resolution is documented below."
    ))
    story.append(sp(6))

    challenges = [
        (
            "CSVSearchTool required OpenAI embeddings",
            "ORANGE",
            "CSVSearchTool internally calls OpenAI's <code>text-embedding-ada-002</code> "
            "to build a FAISS index. Without <code>OPENAI_API_KEY</code> the import raises "
            "<i>AuthenticationError</i> before any agent even runs.",
            "Wrote <b>DirectCSVTool</b> — a pure-pandas BaseTool that performs keyword-routed "
            "DataFrame operations. Claude's 200k context window makes vector search redundant "
            "for CSVs up to ~50k rows."
        ),
        (
            "CrewAI memory=True requires OpenAI gpt-4o-mini",
            "ORANGE",
            "When <code>memory=True</code> is set on the Crew, CrewAI initialises a "
            "LongTermMemory backend that calls <code>gpt-4o-mini</code> for embedding "
            "and retrieval. The call fires at crew startup, before any task begins.",
            "Set <code>memory=False</code> at both Crew and Agent level. Context continuity "
            "is achieved through the <code>context=</code> chain on Task objects, "
            "which passes raw task output forward at zero extra cost."
        ),
        (
            "FileWriterTool silently truncates large reports",
            "ORANGE",
            "FileWriterTool has an undocumented content size limit. Reports over ~8 kB "
            "were written with the last 30–40% missing, with no error raised.",
            "Removed FileWriterTool from the Insight Reporter's tool list entirely. "
            "The reporter writes its full output as its <i>final_answer</i>, and "
            "<code>output_file='outputs/final_report.md'</code> on the Task object "
            "captures it to disk reliably."
        ),
        (
            "Windows charmap codec error on UTF-8 output",
            "ORANGE",
            "Windows defaults to <code>cp1252</code> for file I/O. Agent outputs "
            "containing em-dashes, smart quotes, or other non-ASCII characters raised "
            "<i>UnicodeEncodeError: charmap codec can't encode character</i>.",
            "Set <code>os.environ['PYTHONUTF8'] = '1'</code> and "
            "<code>os.environ['PYTHONIOENCODING'] = 'utf-8'</code> at the top of "
            "<code>crew.py</code>, before any file operations. All "
            "<code>write_text()</code> calls use <code>encoding='utf-8'</code>."
        ),
        (
            "crewai.LLM() validates provider at import time",
            "ORANGE",
            "Unit tests that imported <code>src.agents</code> triggered Anthropic "
            "provider validation inside <code>crewai.LLM.__new__</code>, requiring a "
            "real <code>ANTHROPIC_API_KEY</code> even when no LLM call was made.",
            "Extracted LLM construction into <code>get_llm()</code> in "
            "<code>agents.py</code>. Tests patch "
            "<code>src.agents.get_llm</code> to return the model name string directly, "
            "bypassing provider validation entirely."
        ),
    ]

    for title, color_name, problem, solution in challenges:
        bg_color = ORANGE_LT if color_name == "ORANGE" else BLUE_LT
        story.append(KeepTogether([
            Paragraph(f"<b>Challenge: {title}</b>", H2),
            ColorBox(
                Paragraph(f"<b>Problem:</b>  {problem}<br/><br/>"
                          f"<b>Solution:</b>  {solution}", BODY),
                bg=bg_color, border=ORANGE if color_name == "ORANGE" else BLUE_MID,
                pad=10
            ),
            sp(10),
        ]))

    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    #  SECTION 6 — RL FEEDBACK LOOP
    # ══════════════════════════════════════════════════════════════════════════
    story += section("6", "RL Feedback Loop Design")

    story.append(p(
        "The RL Feedback Loop (<code>src/rl_feedback.py</code>) provides a lightweight "
        "reinforcement-learning-inspired quality signal that improves agent prompts "
        "across runs without requiring human annotation or a reward model."
    ))
    story.append(sp(4))

    story.append(h2("6.1  Composite Score Formula"))
    story.append(ColorBox(
        Paragraph(
            "composite = completeness × 0.4  +  specificity × 0.3  +  actionability × 0.3",
            CODE),
        bg=PURPLE_LT, border=PURPLE, pad=10
    ))
    story.append(sp(6))

    story.append(h2("6.2  Score Dimensions"))

    dim_headers = ["Dimension", "Weight", "Measurement Method", "Score Range"]
    dim_rows = [
        ["Completeness", "40%",
         "Fraction of role-specific keywords present in output\n"
         "(e.g. 'missing', 'outlier', 'null', 'dtype', 'clean' for Data Cleaner)",
         "0.0 – 1.0"],
        ["Specificity", "30%",
         "Count of numeric tokens (regex \\b\\d+\\.?\\d*\\b) divided by 20;\n"
         "capped at 1.0 — 20+ numbers → perfect specificity score",
         "0.0 – 1.0"],
        ["Actionability", "30%",
         "Count of action words (recommend, should, suggest, consider,\n"
         "improve, increase, decrease, optimize, focus, investigate)\n"
         "divided by 4; capped at 1.0",
         "0.0 – 1.0"],
    ]
    col_w3 = [3.2 * cm, 1.6 * cm, 8.2 * cm, 2.0 * cm]
    story.append(make_table(dim_headers, dim_rows, col_w3,
                            header_bg=PURPLE, stripe=PURPLE_LT))
    story.append(sp(8))

    story.append(h2("6.3  Role Keyword Sets"))
    story.append(p(
        "Completeness scoring is role-aware. Each agent role is mapped to a "
        "set of five expected domain keywords:"
    ))
    kw_headers = ["Agent Role", "Expected Keywords"]
    kw_rows = [
        ["data_cleaner",       "missing · outlier · null · dtype · clean"],
        ["statistical_analyst","mean · median · correlation · trend · distribution"],
        ["insight_reporter",   "recommend · finding · insight · summary · conclusion"],
        ["controller",         "task · delegate · assign · complete · workflow"],
    ]
    col_kw = [4.5 * cm, W - ML - MR - 4.5 * cm]
    story.append(make_table(kw_headers, kw_rows, col_kw,
                            header_bg=PURPLE, stripe=PURPLE_LT))
    story.append(sp(8))

    story.append(h2("6.4  get_improvement_hint() — Closed-Loop Prompting"))
    story.append(p(
        "After each run, <code>score_output()</code> appends a JSON entry to "
        "<code>outputs/rl_feedback_log.json</code>. Before the next run, "
        "<code>get_improvement_hint(agent_role)</code> reads the last three entries "
        "for each agent and computes average scores per dimension. If any average "
        "falls below its threshold, a targeted hint string is appended to that "
        "agent's <code>goal</code> parameter:"
    ))
    hint_rows = [
        ["completeness < 0.6",
         '"Make sure to address ALL required analysis points thoroughly."'],
        ["specificity < 0.5",
         '"Include specific numbers, percentages, and statistics in your response."'],
        ["actionability < 0.5",
         '"Provide clear, actionable recommendations based on your findings."'],
    ]
    col_hint = [4.0 * cm, W - ML - MR - 4.0 * cm]
    story.append(make_table(
        ["Trigger Condition", "Injected Hint String"],
        hint_rows, col_hint, header_bg=PURPLE, stripe=PURPLE_LT))
    story.append(sp(6))
    story.append(p(
        "On the first run there is no history, so <code>get_improvement_hint()</code> "
        "returns an empty string and no hint is injected. This avoids polluting the "
        "initial prompt with unsolicited feedback."
    ))
    story.append(PageBreak())

    # ══════════════════════════════════════════════════════════════════════════
    #  SECTION 7 — LIMITATIONS AND FUTURE WORK
    # ══════════════════════════════════════════════════════════════════════════
    story += section("7", "Limitations and Future Work")

    story.append(h2("7.1  Current Limitations"))
    story.append(sp(2))

    lims = [
        ("Heuristic keyword scoring",
         "The RL feedback loop uses regex keyword matching, not semantic understanding. "
         "An agent could score perfectly on completeness by mentioning the right words "
         "without providing genuinely useful analysis. The scores are a proxy signal, "
         "not a ground-truth quality measurement."),
        ("Memory disabled",
         "Setting memory=False means agents cannot recall information from previous "
         "crew runs. Each invocation starts fresh. Long-running analytical projects "
         "that benefit from historical context would require an alternative vector "
         "store (e.g. Chroma or Weaviate) configured without OpenAI dependencies."),
        ("Non-deterministic LLM outputs",
         "Claude's outputs vary between runs even with temperature=0.2. The same "
         "CSV may produce slightly different findings, anomaly interpretations, or "
         "recommendation phrasings on consecutive runs. This limits reproducibility "
         "for compliance-grade analytics."),
        ("Single-file input only",
         "The current pipeline accepts exactly one CSV file per run. Multi-file "
         "analysis (e.g. joining sales with returns or inventory data) would require "
         "schema-detection logic and a join orchestration step before the cleaning task."),
        ("No schema validation",
         "The system assumes the input CSV has meaningful column names and at least "
         "one numeric column. Files with only categorical data, no header row, or "
         "non-standard delimiters will produce degraded or empty tool outputs."),
    ]
    for title, body_text in lims:
        story.append(KeepTogether([
            Paragraph(f"<b>{title}</b>", H2),
            p(body_text),
            sp(4),
        ]))

    story.append(h2("7.2  Future Work"))
    future = [
        "<b>LLM-as-judge scoring</b> — replace keyword heuristics with a second "
        "Claude call that evaluates output quality on a structured rubric, providing "
        "semantic feedback rather than surface-level keyword matching.",
        "<b>Streamlit UI</b> — wrap the pipeline in a browser-based interface where "
        "users can upload a CSV, watch the agent log stream in real time, and download "
        "the final report without using the command line.",
        "<b>Multi-file and join support</b> — add a schema-detection pre-task that "
        "identifies common keys across multiple CSVs and generates a merge plan before "
        "passing the unified dataset to the cleaning agent.",
        "<b>Alternative memory backend</b> — integrate ChromaDB or another "
        "embedding-free vector store so memory=True can be enabled without an OpenAI "
        "dependency, giving agents cross-run recall.",
        "<b>Automated report scheduling</b> — add a cron-based trigger layer so the "
        "pipeline can run nightly on a refreshed data file and email the updated "
        "report to stakeholders automatically.",
        "<b>Expanded tool set</b> — add a <i>DataVisualisationTool</i> that generates "
        "matplotlib charts (saved as PNGs) and embeds them in the markdown report for "
        "richer executive summaries.",
    ]
    for item in future:
        story.append(bl(item))
        story.append(sp(2))

    story.append(sp(10))
    story.append(rule())
    story.append(sp(4))
    story.append(Paragraph(
        f"<i>Report generated automatically by DataSherlock on "
        f"{date.today().strftime('%B %d, %Y')}. "
        f"All content reflects the codebase state at time of generation.</i>",
        CAPTION))

    return story


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    doc   = make_doc(OUT)
    story = build_story()

    # First page → Cover template; switch to Content after first PageBreak
    story.insert(0, NextPageTemplate("Cover"))

    for i, el in enumerate(story):
        if isinstance(el, PageBreak):
            story.insert(i + 1, NextPageTemplate("Content"))
            break

    doc.build(story)
    print(f"PDF written -> {OUT.resolve()}")
