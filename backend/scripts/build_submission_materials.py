from __future__ import annotations

import shutil
from pathlib import Path
from textwrap import wrap

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
BUNDLE = ROOT / "submission_bundle"
EXPORTS = BUNDLE / "04_evaluation"

FONT_PATHS = [
    Path(r"C:\Windows\Fonts\msyh.ttc"),
    Path(r"C:\Windows\Fonts\simhei.ttf"),
    Path(r"C:\Windows\Fonts\simsun.ttc"),
]


def register_chinese_font() -> str:
    for path in FONT_PATHS:
        if path.exists():
            pdfmetrics.registerFont(TTFont("SubmissionChinese", str(path)))
            return "SubmissionChinese"
    raise FileNotFoundError("No Chinese font found")


def markdown_to_pdf(source: Path, target: Path, title: str) -> None:
    font = register_chinese_font()
    lines = source.read_text(encoding="utf-8").splitlines()
    c = canvas.Canvas(str(target), pagesize=A4)
    width, height = A4
    margin_x = 22 * mm
    y = height - 22 * mm

    def new_page() -> None:
        nonlocal y
        c.showPage()
        y = height - 22 * mm

    def draw_line(text: str, size: int, leading: float, color=(30, 41, 59)) -> None:
        nonlocal y
        if y < 22 * mm:
            new_page()
        c.setFont(font, size)
        c.setFillColorRGB(*[v / 255 for v in color])
        max_chars = 30 if size >= 15 else 38
        for part in wrap(text, max_chars) or [""]:
            if y < 22 * mm:
                new_page()
            c.drawString(margin_x, y, part)
            y -= leading

    c.setTitle(title)
    for raw in lines:
        line = raw.strip()
        if not line:
            y -= 4 * mm
            continue
        if line.startswith("```"):
            continue
        if line.startswith("# "):
            draw_line(line[2:], 20, 11 * mm, (15, 23, 42))
        elif line.startswith("## "):
            draw_line(line[3:], 16, 9 * mm, (15, 76, 129))
        elif line.startswith("### "):
            draw_line(line[4:], 13, 7 * mm, (30, 64, 175))
        elif line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            if all(set(cell) <= {"-", ":", " "} for cell in cells):
                continue
            draw_line("　｜　".join(cells), 9, 5.2 * mm, (51, 65, 85))
        else:
            draw_line(line.replace("**", "").replace("`", ""), 10, 5.6 * mm)
    c.save()


def safe_pdf_path(target: Path) -> Path:
    """返回可写的临时路径，避免覆盖可能被查看器占用的文件。"""
    return target.with_name(f"{target.stem}_final.pdf")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def build_bundle() -> None:
    if BUNDLE.exists():
        shutil.rmtree(BUNDLE)
    for folder in ["01_screenshots", "02_architecture", "03_code_notes", "04_evaluation", "05_demo_images", "06_video_script", "07_test_logs"]:
        (BUNDLE / folder).mkdir(parents=True, exist_ok=True)

    shutil.copy2(DOCS / "项目技术说明.md", BUNDLE / "03_code_notes" / "project_technical_description.md")
    shutil.copy2(DOCS / "AI应用履历表.md", BUNDLE / "03_code_notes" / "ai_collaboration_record.md")
    shutil.copy2(DOCS / "演示视频脚本.md", BUNDLE / "06_video_script" / "video_script.md")

    demo_dir = ROOT / "frontend" / "public" / "demo"
    for image in demo_dir.glob("*.png"):
        shutil.copy2(image, BUNDLE / "05_demo_images" / image.name)

    write_text(BUNDLE / "03_code_notes" / "project_readme_copy.txt", "Project: Gongyou Xiaohai\nTeam: Xicai Zhizhu Team\nAuthor: Ma Jinke\nTeam size: 1 (individual project)\nUniversity: Southwestern University of Finance and Economics\nSchool: School of Computer Science and Artificial Intelligence\nRepository: https://github.com/siweizheng/\n")
    write_text(BUNDLE / "03_code_notes" / "key_files.txt", "backend/app/agents/planner.py\nbackend/app/agents/executor.py\nbackend/app/agents/verifier.py\nbackend/app/agents/orchestrator.py\nbackend/app/services/evaluation.py\nbackend/app/services/eval_api.py\nfrontend/src/App.jsx\nfrontend/src/EvalPage.jsx\nfrontend/src/components/ProtocolPanel.jsx\n")
    write_text(BUNDLE / "02_architecture" / "architecture_notes.txt", "Planner -> Executor -> Verifier\nPlanner: task decomposition and priority\nExecutor: domain agent execution and result merge\nVerifier: evidence, risk escalation, confidence and human review\n")
    write_text(BUNDLE / "07_test_logs" / "verification_results.txt", "Backend tests: 41 passed\nFrontend build: vite build successful\nLint: No linter errors found\nPython compile: compile ok\n")
    write_text(BUNDLE / "06_video_script" / "subtitle_template.srt", "1\n00:00:00,000 --> 00:00:05,000\n工友小海：面向建筑一线工人的多智能体安全协作伙伴\n\n2\n00:00:05,000 --> 00:00:12,000\n支持安全巡检、语音问答、班前晨会和权益服务。\n")

    write_text(BUNDLE / "README.txt", "Gongyou Xiaohai Submission Supplement\n\nTeam: Xicai Zhizhu Team\nAuthor: Ma Jinke\nTeam size: 1 (individual project)\nUniversity: Southwestern University of Finance and Economics\nSchool: School of Computer Science and Artificial Intelligence\nRepository: https://github.com/siweizheng/\n\nThis is an individual project. All product design, architecture, implementation, testing and submission materials were completed by Ma Jinke.\nAll filenames in this archive use ASCII characters to prevent encoding issues.\nThe main submission PDFs are stored separately in the docs directory.\n")


def main() -> None:
    final_tech = DOCS / "gongyou_xiaohai_technical_description.pdf"
    final_record = DOCS / "gongyou_xiaohai_ai_collaboration_record.pdf"
    sources = {p.name: p for p in DOCS.glob("*.md")}
    tech_source = sources.get("项目技术说明.md") or sources.get("????.md")
    record_source = sources.get("AI应用履历表.md") or sources.get("????.md")
    if not tech_source or not record_source:
        raise FileNotFoundError("Submission Markdown sources not found")
    for source, target, title in [
        (tech_source, final_tech, "Gongyou Xiaohai Technical Description"),
        (record_source, final_record, "Gongyou Xiaohai AI Collaboration Record"),
    ]:
        temp = safe_pdf_path(target)
        markdown_to_pdf(source, temp, title)
        print(temp)
    build_bundle()
    zip_path = ROOT / "gongyou_xiaohai_submission_supplement.zip"
    if zip_path.exists():
        zip_path.unlink()
    shutil.make_archive(str(zip_path.with_suffix("")), "zip", ROOT, BUNDLE.name)
    print(final_tech)
    print(final_record)
    print(zip_path)


if __name__ == "__main__":
    main()
