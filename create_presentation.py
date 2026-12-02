from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "DeepGuard_Research_Presentation.pptx"
APP_IMAGE = ROOT / "WhatsApp Image 2026-11-28 at 1.55.15 PM.jpeg"

NAVY = RGBColor(11, 31, 58)
BLUE = RGBColor(37, 99, 235)
CYAN = RGBColor(14, 165, 233)
GREEN = RGBColor(16, 185, 129)
AMBER = RGBColor(245, 158, 11)
RED = RGBColor(239, 68, 68)
SLATE = RGBColor(71, 85, 105)
LIGHT = RGBColor(247, 250, 252)
MID = RGBColor(226, 232, 240)
WHITE = RGBColor(255, 255, 255)
DARK = RGBColor(15, 23, 42)
MUTED = RGBColor(100, 116, 139)


prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)


def add_bg(slide, color=WHITE):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    shape.fill.solid()
    shape.fill.fore_color.rgb = color
    shape.line.fill.background()
    slide.shapes._spTree.remove(shape._element)
    slide.shapes._spTree.insert(2, shape._element)


def add_header(slide, title, section=None):
    title_shape = slide.shapes.add_textbox(Inches(0.7), Inches(0.38), Inches(10.8), Inches(0.65))
    p = title_shape.text_frame.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = "Aptos Display"
    r.font.size = Pt(28)
    r.font.bold = True
    r.font.color.rgb = NAVY
    if section:
        s = slide.shapes.add_textbox(Inches(11.55), Inches(0.45), Inches(1.1), Inches(0.35))
        p = s.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT
        r = p.add_run()
        r.text = section.upper()
        r.font.name = "Aptos"
        r.font.size = Pt(9)
        r.font.bold = True
        r.font.color.rgb = BLUE


def add_footer(slide, number):
    line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(7.08), Inches(11.95), Inches(0.012))
    line.fill.solid()
    line.fill.fore_color.rgb = MID
    line.line.fill.background()
    box = slide.shapes.add_textbox(Inches(12.1), Inches(7.12), Inches(0.55), Inches(0.22))
    p = box.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.RIGHT
    r = p.add_run()
    r.text = str(number)
    r.font.name = "Aptos"
    r.font.size = Pt(8)
    r.font.color.rgb = MUTED


def textbox(slide, x, y, w, h, text, size=16, color=DARK, bold=False, align=PP_ALIGN.LEFT):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    r = p.add_run()
    r.text = text
    r.font.name = "Aptos"
    r.font.size = Pt(size)
    r.font.bold = bold
    r.font.color.rgb = color
    return shape


def card(slide, x, y, w, h, title, body, accent=BLUE):
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = WHITE
    s.line.color.rgb = MID
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(0.07), Inches(h))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()
    textbox(slide, x + 0.25, y + 0.18, w - 0.45, 0.35, title, 16, NAVY, True)
    textbox(slide, x + 0.25, y + 0.62, w - 0.45, h - 0.76, body, 11, SLATE)


def bullet_box(slide, x, y, w, h, items, size=15, accent=BLUE):
    shape = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = shape.text_frame
    tf.clear()
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.font.name = "Aptos"
        p.font.size = Pt(size)
        p.font.color.rgb = SLATE
        p.space_after = Pt(10)
        p.text = "•  " + item


slide_no = 1


# 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, NAVY)
accent = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.16), Inches(7.5))
accent.fill.solid()
accent.fill.fore_color.rgb = CYAN
accent.line.fill.background()
textbox(slide, 0.75, 1.05, 11.8, 1.55,
        "AI-Powered Deepfake Voice\n& Scam Call Detector",
        34, WHITE, True)
textbox(slide, 0.78, 3.05, 8.8, 0.55,
        "DeepGuard: secure, explainable, privacy-aware voice-risk review",
        19, RGBColor(191, 219, 254), False)
textbox(slide, 0.78, 4.15, 7.8, 0.9,
        "Research presentation  |  Department of Artificial Intelligence\nVishwakarma University, Pune",
        13, WHITE)
textbox(slide, 10.55, 5.83, 1.7, 0.85, "DEEP\nGUARD", 20, CYAN, True, PP_ALIGN.RIGHT)


# 2
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Why this problem matters", "Context")
card(slide, 0.7, 1.35, 3.75, 2.05, "Human-like synthesis", "Modern TTS and voice-conversion tools can closely reproduce tone, rhythm, accent, and spoken patterns.", RED)
card(slide, 4.78, 1.35, 3.75, 2.05, "Low trust in existing checks", "Traditional voice authentication struggles with advanced synthetic speech and often lacks clear explanations.", AMBER)
card(slide, 8.86, 1.35, 3.75, 2.05, "Real-world consequences", "Impersonation, financial fraud, social engineering, misinformation, and identity-verification abuse.", BLUE)
textbox(slide, 0.75, 4.05, 11.7, 0.55, "Central challenge", 17, NAVY, True)
textbox(slide, 0.75, 4.65, 11.7, 1.15,
        "Detect suspicious synthetic audio and scam language while preserving consent, uncertainty, privacy, and human review.",
        24, DARK, True)
add_footer(slide, slide_no)


# 3
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Research objectives", "Objectives")
bullet_box(slide, 0.9, 1.35, 5.7, 4.8, [
    "Develop an AI-assisted voice authenticity pipeline.",
    "Separate audio synthesis evidence from scam-language evidence.",
    "Build a responsive, consent-driven React workspace.",
    "Protect scans and metadata with authenticated, owner-scoped access.",
    "Make uncertainty, model state, and limitations explicit.",
    "Measure performance with reproducible classification metrics.",
], 17)
card(slide, 7.05, 1.35, 5.55, 4.65, "Design principle",
     "A model score is an evidence signal—not a definitive verdict, fraud probability, or proof that a caller is malicious.",
     GREEN)
add_footer(slide, slide_no)


# 4
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Literature & benchmark landscape", "Review")
rows = [
    ("ASVspoof 5", "Real-world conditions", "Modern benchmark"),
    ("Fake Speech Wild", "254h social-media audio", "Distribution shift"),
    ("PartialSpoof", "Segment-level edits", "Fine-grained detection"),
    ("SASV", "ASV + countermeasure", "Joint optimization"),
    ("SSL vocoder studies", "Large synthetic expansion", "Improved robustness"),
]
textbox(slide, 0.8, 1.25, 3.1, 0.35, "Benchmark", 12, MUTED, True)
textbox(slide, 4.0, 1.25, 3.9, 0.35, "Resource / focus", 12, MUTED, True)
textbox(slide, 8.2, 1.25, 4.2, 0.35, "Key contribution", 12, MUTED, True)
for i, (a, b, c) in enumerate(rows):
    y = 1.75 + i * 0.82
    shade = LIGHT if i % 2 == 0 else WHITE
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.7), Inches(y), Inches(11.95), Inches(0.62))
    s.fill.solid(); s.fill.fore_color.rgb = shade; s.line.color.rgb = MID
    textbox(slide, 0.92, y + 0.12, 2.85, 0.35, a, 13, NAVY, True)
    textbox(slide, 4.0, y + 0.12, 3.8, 0.35, b, 12, SLATE)
    textbox(slide, 8.2, y + 0.12, 3.9, 0.35, c, 12, SLATE)
textbox(slide, 0.75, 6.25, 11.7, 0.45,
        "Key takeaway: robustness, interpretability, partial edits, and in-the-wild evaluation are as important as clean accuracy.",
        13, BLUE, True)
add_footer(slide, slide_no)


# 5
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Proposed system", "Solution")
steps = [
    ("1", "Input", "WAV / PCM or MP3"),
    ("2", "Preprocess", "Mono, 16 kHz, validate"),
    ("3", "Analyse", "Spectral features / baseline"),
    ("4", "Separate signals", "Voice + scam language"),
    ("5", "Review", "Dashboard + privacy controls"),
]
for i, (n, t, b) in enumerate(steps):
    x = 0.7 + i * 2.48
    c = BLUE if i < 3 else CYAN
    circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(1.55), Inches(0.55), Inches(0.55))
    circle.fill.solid(); circle.fill.fore_color.rgb = c; circle.line.fill.background()
    textbox(slide, x, 1.66, 0.55, 0.25, n, 12, WHITE, True, PP_ALIGN.CENTER)
    textbox(slide, x + 0.65, 1.54, 1.65, 0.32, t, 14, NAVY, True)
    textbox(slide, x + 0.65, 1.96, 1.65, 0.45, b, 10, MUTED)
    if i < 4:
        line = slide.shapes.add_shape(MSO_SHAPE.CHEVRON, Inches(x + 2.05), Inches(1.75), Inches(0.32), Inches(0.22))
        line.fill.solid(); line.fill.fore_color.rgb = MID; line.line.fill.background()
card(slide, 0.7, 3.05, 3.75, 2.55, "Explainable evidence",
     "Audio quality diagnostics, bounded segment scores, top baseline feature weights, and transparent categories.",
     GREEN)
card(slide, 4.78, 3.05, 3.75, 2.55, "Privacy by design",
     "Raw audio is memory-only by default. Transcript text is not stored or returned. Playback retention is explicit.",
     BLUE)
card(slide, 8.86, 3.05, 3.75, 2.55, "Human review",
     "Separate voice and scam-language signals keep the user in control and prevent an automatic fraud decision.",
     AMBER)
add_footer(slide, slide_no)


# 6
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Application architecture", "Architecture")
layers = [
    ("REACT + VITE", "Authentication · upload · preview · history · charts", BLUE),
    ("FLASK API", "Validation · authorization · scan jobs · polling", CYAN),
    ("AUDIO + NLP", "Feature extraction · research baseline · local transcript rules", GREEN),
    ("FIRESTORE / GRIDFS", "Owner-scoped metadata · optional short-lived playback", AMBER),
]
for i, (title, body, color) in enumerate(layers):
    y = 1.35 + i * 1.15
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.15), Inches(y), Inches(10.9), Inches(0.85))
    s.fill.solid(); s.fill.fore_color.rgb = WHITE; s.line.color.rgb = MID
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(1.15), Inches(y), Inches(2.05), Inches(0.85))
    bar.fill.solid(); bar.fill.fore_color.rgb = color; bar.line.fill.background()
    textbox(slide, 1.35, y + 0.24, 1.65, 0.34, title, 12, WHITE, True)
    textbox(slide, 3.45, y + 0.21, 7.9, 0.40, body, 14, DARK)
textbox(slide, 1.15, 6.15, 10.9, 0.55,
        "Optional production services: Redis queue, dedicated worker, MongoDB GridFS, Firebase Admin verification",
        12, MUTED, False, PP_ALIGN.CENTER)
add_footer(slide, slide_no)


# 7
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Application preview", "Demo")
if APP_IMAGE.exists():
    slide.shapes.add_picture(str(APP_IMAGE), Inches(0.75), Inches(1.35), width=Inches(4.25), height=Inches(5.45))
card(slide, 5.35, 1.35, 3.45, 1.55, "Overview", "Metrics, readiness, latest scans, and clear system status.", BLUE)
card(slide, 9.0, 1.35, 3.45, 1.55, "Upload", "Consent checks, browser preview, transcript input, and privacy controls.", GREEN)
card(slide, 5.35, 3.15, 3.45, 1.55, "Scan history", "Owner-protected metadata and queued/processing/completed states.", CYAN)
card(slide, 9.0, 3.15, 3.45, 1.55, "Result review", "Separate voice and scam-language signals with playback and evidence.", AMBER)
textbox(slide, 5.35, 5.18, 7.1, 1.15,
        "The live preview is read-only. Private APIs, account data, and sample scans are not used in preview mode.",
        16, NAVY, True)
add_footer(slide, slide_no)


# 8
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Methodology & preprocessing", "Method")
card(slide, 0.7, 1.35, 3.75, 4.8, "Audio preparation",
     "Discover authorized real/fake sources\n\nDecode MP3/WAV to mono PCM\n\nResample to 16 kHz\n\nAccept bounded clips: 1–300 seconds\n\nRemove silence, normalize, and validate",
     BLUE)
card(slide, 4.78, 1.35, 3.75, 4.8, "Feature learning",
     "36-feature log-spectrum / RMS / zero-crossing contract\n\nNumPy logistic-regression baseline\n\nFixed threshold: 0.5\n\nTraining-only normalization\n\nSafe JSON model artifact",
     GREEN)
card(slide, 8.86, 1.35, 3.75, 4.8, "Evaluation controls",
     "Filename-based grouping heuristic\n\nExact saved holdout membership\n\nNo train/test overlap\n\nHeld-out metrics and confusion matrix\n\nSeparate external-audit requirement",
     AMBER)
add_footer(slide, slide_no)


# 9
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Runnable research baseline", "Evidence")
metrics = [
    ("97.03%", "Accuracy"),
    ("97.12%", "Precision"),
    ("96.61%", "Recall"),
    ("96.87%", "F1 score"),
    ("0.9974", "ROC-AUC"),
]
for i, (value, label) in enumerate(metrics):
    x = 0.7 + i * 2.39
    s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.45), Inches(2.12), Inches(1.32))
    s.fill.solid(); s.fill.fore_color.rgb = NAVY; s.line.fill.background()
    textbox(slide, x, 1.72, 2.12, 0.42, value, 24, WHITE, True, PP_ALIGN.CENTER)
    textbox(slide, x, 2.25, 2.12, 0.25, label, 11, RGBColor(191, 219, 254), False, PP_ALIGN.CENTER)
textbox(slide, 0.75, 3.35, 3.1, 0.35, "Held-out split", 14, NAVY, True)
bullet_box(slide, 0.75, 3.82, 3.8, 2.15, [
    "808 held-out clips",
    "424 real / 384 fake",
    "312 inferred filename groups",
    "Seed 1337",
], 14)
textbox(slide, 4.75, 3.35, 3.1, 0.35, "Confusion matrix", 14, NAVY, True)
matrix = [["413 TN", "11 FP"], ["13 FN", "371 TP"]]
for r in range(2):
    for c in range(2):
        x = 4.75 + c * 1.55
        y = 3.82 + r * 1.05
        s = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(1.38), Inches(0.78))
        s.fill.solid(); s.fill.fore_color.rgb = LIGHT if (r + c) % 2 == 0 else WHITE; s.line.color.rgb = MID
        textbox(slide, x, y + 0.23, 1.38, 0.25, matrix[r][c], 14, NAVY, True, PP_ALIGN.CENTER)
textbox(slide, 8.15, 3.35, 4.3, 0.35, "Operational caveat", 14, NAVY, True)
textbox(slide, 8.15, 3.82, 4.25, 1.85,
        "62.38 ms mean batch preprocessing/prediction per clip\n\nExcludes MP3 prep, network, authentication, and database latency.\n\nThis is not end-to-end or real-time call detection.",
        14, SLATE)
add_footer(slide, slide_no)


# 10
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Paper result vs. implementation evidence", "Validation")
card(slide, 0.7, 1.45, 5.75, 4.5, "Paper prototype",
     "Balanced 1,000-sample dataset\n\nCNN-RNN planned and reported\n\nMFCC + spectrogram features\n\nReported 98% test accuracy\n\nConfusion matrix: 21 real and 19 fake correctly classified",
     BLUE)
card(slide, 6.88, 1.45, 5.75, 4.5, "Current runnable baseline",
     "4,042 unique prepared clips\n\n36-feature NumPy logistic baseline\n\nFilename-grouped held-out evaluation\n\nMeasured 97.03% accuracy\n\n808 held-out clips; 0.9974 ROC-AUC",
     GREEN)
textbox(slide, 0.75, 6.22, 11.85, 0.48,
        "These are not interchangeable claims: the 98% figure is the paper prototype report; the 97.03% result is the repository baseline.",
        13, RED, True, PP_ALIGN.CENTER)
add_footer(slide, slide_no)


# 11
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Privacy, security & explainability", "Trust")
card(slide, 0.7, 1.35, 3.75, 4.65, "Consent",
     "Separate consent for recording submission and transcript review.\n\nNo call recording is assumed.\n\nRead-only preview never calls private APIs.",
     BLUE)
card(slide, 4.78, 1.35, 3.75, 4.65, "Data minimization",
     "Metadata-only history\n\n30-day retention design\n\nOptional owner-protected playback\n\nTranscript text hidden and not persisted",
     GREEN)
card(slide, 8.86, 1.35, 3.75, 4.65, "Interpretability",
     "Separate voice and scam signals\n\nAudio-quality gates\n\nSegment-level evidence\n\nBaseline feature weights\n\nNo automatic fraud decision",
     AMBER)
add_footer(slide, slide_no)


# 12
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Demo flow", "Walkthrough")
demo = [
    ("01", "Open preview", "Explore the dashboard without account data."),
    ("02", "Choose recording", "Upload a valid WAV or MP3, with consent."),
    ("03", "Add transcript", "Optional paste or locally generated text."),
    ("04", "Submit scan", "Validation, queueing, and processing states."),
    ("05", "Review result", "Voice signal, scam-language signal, diagnostics."),
]
for i, (num, title, body) in enumerate(demo):
    y = 1.25 + i * 1.03
    circle = slide.shapes.add_shape(MSO_SHAPE.OVAL, Inches(0.8), Inches(y), Inches(0.62), Inches(0.62))
    circle.fill.solid(); circle.fill.fore_color.rgb = BLUE if i < 3 else CYAN; circle.line.fill.background()
    textbox(slide, 0.8, y + 0.17, 0.62, 0.25, num, 11, WHITE, True, PP_ALIGN.CENTER)
    textbox(slide, 1.65, y, 2.2, 0.35, title, 15, NAVY, True)
    textbox(slide, 3.9, y, 8.4, 0.55, body, 13, SLATE)
add_footer(slide, slide_no)


# 13
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide)
add_header(slide, "Limitations & future work", "Outlook")
card(slide, 0.7, 1.35, 3.75, 4.65, "Current limits",
     "Heuristic filename grouping\n\nNo independently audited speaker/generator split\n\nNo calibrated scam probability\n\nNo live telephony capture\n\nLocal transcript rules require validation",
     RED)
card(slide, 4.78, 1.35, 3.75, 4.65, "Next research",
     "Verified external corpus\n\nSpeaker/generator-disjoint tests\n\nCalibration and threshold analysis\n\nMultilingual scam-language evaluation\n\nPartial and segment-level deepfakes",
     AMBER)
card(slide, 8.86, 1.35, 3.75, 4.65, "Production readiness",
     "Redis + dedicated worker\n\nMongoDB temporary audio storage\n\nAudit logs and alerting\n\nTwilio/SIP only with consent and law\n\nRetention, incident, and model policies",
     GREEN)
add_footer(slide, slide_no)


# 14
slide_no += 1
slide = prs.slides.add_slide(prs.slide_layouts[6])
add_bg(slide, NAVY)
textbox(slide, 0.75, 0.75, 11.8, 0.55, "Conclusion", 18, CYAN, True)
textbox(slide, 0.75, 1.75, 11.7, 1.65,
        "DeepGuard demonstrates a practical, privacy-aware approach to\nAI-assisted audio and language review.",
        32, WHITE, True)
bullet_box(slide, 0.78, 4.05, 11.4, 1.75, [
    "The research baseline is reproducible and promising, but not production-proof.",
    "The application separates voice evidence, scam-language evidence, and human judgment.",
    "Future deployment requires stronger external evaluation, calibration, consent, and monitoring.",
], 17, CYAN)
textbox(slide, 0.78, 6.55, 11.4, 0.35, "Thank you  •  Questions?", 16, RGBColor(191, 219, 254), True)


prs.save(OUT)
print(OUT)

# Add real application screenshots to the preview and demo slides.
try:
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.util import Inches, Pt

    ppt = Presentation(str(OUT))

    def clear_slide(slide):
        for shape in list(slide.shapes):
            slide.shapes._spTree.remove(shape._element)

    def draw_header(slide, title, section):
        title_shape = slide.shapes.add_textbox(Inches(0.7), Inches(0.38), Inches(10.8), Inches(0.65))
        p = title_shape.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = title
        r.font.name = "Aptos Display"
        r.font.size = Pt(28)
        r.font.bold = True
        r.font.color.rgb = NAVY
        s = slide.shapes.add_textbox(Inches(11.55), Inches(0.45), Inches(1.1), Inches(0.35))
        p = s.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.RIGHT
        r = p.add_run()
        r.text = section.upper()
        r.font.name = "Aptos"
        r.font.size = Pt(9)
        r.font.bold = True
        r.font.color.rgb = BLUE
        line = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.7), Inches(7.08), Inches(11.95), Inches(0.012))
        line.fill.solid()
        line.fill.fore_color.rgb = MID
        line.line.fill.background()

    def image_frame(slide, image, x, y, w, h, label, number):
        frame = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
        frame.fill.solid()
        frame.fill.fore_color.rgb = WHITE
        frame.line.color.rgb = MID
        from PIL import Image
        with Image.open(image) as im:
            image_ratio = im.width / im.height
        area_width = w - 0.16
        area_height = h - 0.16
        if image_ratio > area_width / area_height:
            fitted_width = area_width
            fitted_height = fitted_width / image_ratio
        else:
            fitted_height = area_height
            fitted_width = fitted_height * image_ratio
        fitted_x = x + 0.08 + (area_width - fitted_width) / 2
        fitted_y = y + 0.08 + (area_height - fitted_height) / 2
        slide.shapes.add_picture(str(image), Inches(fitted_x), Inches(fitted_y),
                                 width=Inches(fitted_width), height=Inches(fitted_height))
        tag = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x + 0.18), Inches(y + h - 0.52),
                                     Inches(0.38), Inches(0.32))
        tag.fill.solid()
        tag.fill.fore_color.rgb = BLUE
        tag.line.fill.background()
        tag.text_frame.text = number
        tag.text_frame.paragraphs[0].alignment = PP_ALIGN.CENTER
        tag.text_frame.paragraphs[0].font.name = "Aptos"
        tag.text_frame.paragraphs[0].font.size = Pt(9)
        tag.text_frame.paragraphs[0].font.bold = True
        tag.text_frame.paragraphs[0].font.color.rgb = WHITE
        caption = slide.shapes.add_textbox(Inches(x + 0.64), Inches(y + h - 0.48),
                                           Inches(w - 0.78), Inches(0.28))
        p = caption.text_frame.paragraphs[0]
        r = p.add_run()
        r.text = label
        r.font.name = "Aptos"
        r.font.size = Pt(10)
        r.font.bold = True
        r.font.color.rgb = NAVY

    preview_slide = ppt.slides[6]
    clear_slide(preview_slide)
    draw_header(preview_slide, "Application preview", "Demo")
    image_frame(preview_slide, ROOT / "screenshot-1796117523099.png",
                0.75, 1.35, 8.15, 4.65, "01  Overview dashboard", "1")
    image_frame(preview_slide, ROOT / "screenshot-17961174966971.png",
                9.18, 1.35, 3.45, 2.55, "02  Secure upload", "2")
    image_frame(preview_slide, ROOT / "screenshot-1796117469047.png",
                9.18, 4.12, 3.45, 2.55, "03  Scan history", "3")

    demo_slide = ppt.slides[11]
    clear_slide(demo_slide)
    draw_header(demo_slide, "Application walkthrough", "Demo")
    steps = [
        ("01", "Explore", ROOT / "screenshot-1796117523099.png",
         "Review model readiness and stored scan outcomes."),
        ("02", "Upload", ROOT / "screenshot-17961174966971.png",
         "Submit consented WAV/MP3 audio with optional transcript."),
        ("03", "Review", ROOT / "screenshot-1796117469047.png",
         "Inspect private scan history and model-version metadata."),
    ]
    for i, (number, title, image, body) in enumerate(steps):
        x = 0.72 + i * 4.25
        image_frame(demo_slide, image, x, 1.45, 3.82, 3.25, title, number)
        textbox_shape = demo_slide.shapes.add_textbox(Inches(x), Inches(4.95), Inches(3.82), Inches(1.2))
        tf = textbox_shape.text_frame
        tf.clear()
        tf.word_wrap = True
        p = tf.paragraphs[0]
        r = p.add_run()
        r.text = body
        r.font.name = "Aptos"
        r.font.size = Pt(12)
        r.font.color.rgb = SLATE

    ppt.save(str(OUT))
    print(f"Screenshot preview updated: {OUT}")
except Exception as exc:
    print(f"Screenshot preview update unavailable: {exc}")

# Also export a PDF copy using the slide text, because Office COM export may
# be unavailable in restricted desktop environments.
try:
    from reportlab.lib.colors import HexColor
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.pdfgen import canvas

    PDF_OUT = ROOT / "DeepGuard_Research_Presentation.pdf"
    page = canvas.Canvas(str(PDF_OUT), pagesize=landscape(letter))
    navy = HexColor("#0B1F3A")
    blue = HexColor("#2563EB")
    slate = HexColor("#475569")
    light = HexColor("#F7FAFC")

    slide_titles = [
        ("AI-Powered Deepfake Voice & Scam Call Detector",
         ["DeepGuard: secure, explainable, privacy-aware voice-risk review",
          "Research presentation | Department of Artificial Intelligence"]),
        ("Why this problem matters",
         ["Human-like synthesis: modern TTS and voice conversion imitate natural speech",
          "Low trust: existing checks struggle with advanced synthetic audio",
          "Real-world consequences: impersonation, fraud, misinformation",
          "Central challenge: detect risk while preserving consent, uncertainty, privacy, and human review"]),
        ("Research objectives",
         ["Develop an AI-assisted voice authenticity pipeline",
          "Separate audio synthesis evidence from scam-language evidence",
          "Build a responsive, consent-driven React workspace",
          "Protect scans with authenticated, owner-scoped access",
          "Make uncertainty, model state, and limitations explicit",
          "Measure performance with reproducible classification metrics"]),
        ("Literature & benchmark landscape",
         ["ASVspoof 5: real-world conditions and modern benchmarking",
          "Fake Speech Wild: in-the-wild social-media distribution shift",
          "PartialSpoof: segment-level edits and fine-grained detection",
          "SASV: joint ASV and countermeasure optimization",
          "SSL studies: larger synthetic training expands robustness"]),
        ("Proposed system",
         ["Input: WAV / PCM or MP3",
          "Preprocess: mono, 16 kHz, duration and format validation",
          "Analyse: spectral features and the research baseline",
          "Separate signals: voice authenticity and scam-language evidence",
          "Review: dashboard, playback, diagnostics, and privacy controls"]),
        ("Application architecture",
         ["React + Vite: authentication, upload, preview, history, and charts",
          "Flask API: validation, authorization, scan jobs, and polling",
          "Audio + NLP: features, baseline inference, and local transcript rules",
          "Firestore / GridFS: owner-scoped metadata and optional playback",
          "Optional production: Redis queue, dedicated worker, alerts"]),
        ("Application preview",
         ["Overview: metrics, model readiness, latest scans",
          "Upload: consent checks, browser preview, transcript input",
          "Scan history: owner-protected metadata and processing states",
          "Result review: separate signals, playback, and evidence",
          "Read-only preview: no private APIs or account data"]),
        ("Methodology & preprocessing",
         ["Audio preparation: decode, resample, normalize, and validate",
          "Feature learning: 36-feature spectrum / RMS / zero-crossing contract",
          "Model: NumPy logistic regression with a fixed 0.5 threshold",
          "Evaluation: filename grouping, exact saved holdout, confusion matrix",
          "Limitation: a separate external-audit corpus is required"]),
        ("Runnable research baseline",
         ["97.03% accuracy", "97.12% fake precision", "96.61% fake recall",
          "96.87% F1 score", "0.9974 ROC-AUC",
          "808 held-out clips: 424 real / 384 fake",
          "62.38 ms mean preprocessing and batch prediction per clip"]),
        ("Paper result vs. implementation evidence",
         ["Paper prototype: 1,000-sample dataset and reported 98% accuracy",
          "Paper confusion matrix: 21 real and 19 fake correctly classified",
          "Runnable baseline: 4,042 prepared clips",
          "Measured baseline: 97.03% accuracy on 808 held-out clips",
          "These are separate claims and must not be merged"]),
        ("Privacy, security & explainability",
         ["Consent: separate recording and transcript permissions",
          "Privacy: metadata-only history and explicit playback retention",
          "Minimization: raw audio not persisted by default",
          "Explainability: quality gates, segment scores, and feature weights",
          "Human review: never an automatic fraud decision"]),
        ("Demo flow",
         ["1. Open the read-only preview",
          "2. Choose a valid WAV or MP3 recording",
          "3. Add optional transcript text or local transcription",
          "4. Submit the scan and watch queue / processing states",
          "5. Review both evidence signals and recording diagnostics"]),
        ("Limitations & future work",
         ["Heuristic filename grouping",
          "No independently audited speaker / generator disjoint split",
          "No calibrated fraud probability",
          "No live telephony capture",
          "Future: external corpus, calibration, multilingual review, monitoring"]),
        ("Conclusion",
         ["DeepGuard demonstrates a practical, privacy-aware review approach",
          "The baseline is reproducible and promising, not production-proof",
          "Voice evidence, language evidence, and human judgment remain separate",
          "Thank you - Questions?",
          ""]),
    ]

    width, height = landscape(letter)
    for index, (title, items) in enumerate(slide_titles, 1):
        page.setFillColor(HexColor("#FFFFFF"))
        page.rect(0, 0, width, height, fill=1, stroke=0)
        page.setFillColor(navy)
        page.rect(0, height - 62, width, 62, fill=1, stroke=0)
        page.setFillColor(HexColor("#FFFFFF"))
        page.setFont("Helvetica-Bold", 23)
        page.drawString(36, height - 43, title)
        y = height - 96
        for item in items:
            if not item:
                continue
            page.setFillColor(light)
            page.roundRect(36, y - 28, width - 72, 38, 7, fill=1, stroke=0)
            page.setFillColor(blue)
            page.circle(58, y - 9, 4, fill=1, stroke=0)
            page.setFillColor(slate)
            page.setFont("Helvetica", 11)
            page.drawString(72, y - 13, item)
            y -= 51
        page.setFillColor(slate)
        page.setFont("Helvetica", 8)
        page.drawRightString(width - 36, 20, f"{index} / 14")
        page.showPage()
    page.save()
    print(PDF_OUT)
except Exception as exc:
    print(f"PDF export unavailable: {exc}")
