#!/usr/bin/env python3
"""Generate four fictional sample PDFs for the fictional company "Nimbus Dynamics".

Requires: pip install reportlab
Output:   sample_docs/*.pdf
"""
from pathlib import Path
from typing import Callable, List, Optional, Tuple

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

OUT_DIR = Path(__file__).resolve().parent.parent / "sample_docs"
FOOTER = "Fictional sample data for demo purposes."

# A section is (heading, [paragraph, ...]). Each section starts on a new page.
Section = Tuple[str, List[str]]

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=20, spaceAfter=14)
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=14, spaceAfter=10)
BODY = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=11, leading=16, spaceAfter=8)


def _page_decorator(title: str, banner: Optional[str]) -> Callable:
    """Return a callback that draws the header banner, footer note and page number."""

    def draw(canvas, doc) -> None:
        canvas.saveState()
        width, height = A4
        if banner:
            canvas.setFillColorRGB(0.7, 0.1, 0.1)
            canvas.setFont("Helvetica-Bold", 12)
            canvas.drawCentredString(width / 2, height - 1.2 * cm, banner)
        canvas.setFillColorRGB(0.35, 0.35, 0.35)
        canvas.setFont("Helvetica", 8)
        canvas.drawString(2 * cm, 1.2 * cm, f"Nimbus Dynamics | {title} | {FOOTER}")
        canvas.drawRightString(width - 2 * cm, 1.2 * cm, f"Page {doc.page}")
        canvas.restoreState()

    return draw


def build_pdf(filename: str, title: str, sections: List[Section], banner: Optional[str] = None) -> None:
    """Write one PDF with a title on the first page and one page per section."""
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(OUT_DIR / filename),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2.2 * cm,
        bottomMargin=2 * cm,
        title=title,
        author="Nimbus Dynamics (fictional)",
    )
    story = []
    for index, (heading, paragraphs) in enumerate(sections):
        if index > 0:
            story.append(PageBreak())
        if index == 0:
            story.append(Paragraph(title, H1))
            story.append(Spacer(1, 4))
        story.append(Paragraph(heading, H2))
        for text in paragraphs:
            story.append(Paragraph(text, BODY))
    decorate = _page_decorator(title, banner)
    doc.build(story, onFirstPage=decorate, onLaterPages=decorate)
    print(f"wrote {OUT_DIR / filename}")


def hr_leave_policy() -> None:
    build_pdf(
        "hr_leave_policy.pdf",
        "HR Leave Policy",
        [
            (
                "1. Purpose and scope",
                [
                    "This policy explains the leave entitlements for all permanent employees of Nimbus Dynamics. "
                    "It applies to full-time and part-time employees, with part-time entitlements pro-rated.",
                    "Leave exists so that employees can rest, recover, and look after their families. "
                    "Managers are expected to support reasonable leave requests.",
                ],
            ),
            (
                "2. Annual leave",
                [
                    "Every full-time employee receives 24 days of paid annual leave per calendar year. "
                    "The leave year runs from 1 January to 31 December.",
                    "Public holidays are not counted against annual leave. New joiners receive annual leave "
                    "pro-rated from their start date.",
                    "Carry-over: employees may carry over a maximum of 5 unused annual leave days into the next year. "
                    "Any days above this cap are forfeited on 31 March of the following year.",
                ],
            ),
            (
                "3. Sick leave",
                [
                    "Employees receive 12 days of paid sick leave per calendar year. "
                    "Sick leave does not carry over to the next year.",
                    "For absences of more than 3 consecutive days, a medical certificate is required. "
                    "Notify your manager before the start of your working day when you are unwell.",
                ],
            ),
            (
                "4. Parental leave",
                [
                    "Maternity leave: 26 weeks of paid leave for the birth parent. "
                    "Employees should give notice at least 15 weeks before the expected due date.",
                    "Paternity leave: 2 weeks of paid leave for the non-birth parent, to be taken within 3 months of the birth "
                    "or adoption placement.",
                ],
            ),
            (
                "5. How to apply for leave",
                [
                    "Submit leave requests in the HR portal at least 2 weeks ahead for annual leave longer than 3 days.",
                    "Your manager approves or declines the request within 3 working days. Approved leave appears in the team calendar.",
                    "Sick leave and emergency leave can be recorded in the portal on the day you return.",
                ],
            ),
        ],
    )


def it_security_policy() -> None:
    build_pdf(
        "it_security_policy.pdf",
        "IT Security Policy",
        [
            (
                "1. Purpose",
                [
                    "This policy sets the minimum security rules for everyone who uses Nimbus Dynamics systems, "
                    "devices, and data. It applies to employees, contractors, and interns.",
                ],
            ),
            (
                "2. Passwords and multi-factor authentication",
                [
                    "Passwords must be at least 14 characters long and must not be reused across systems. "
                    "A password manager approved by IT should be used to store them.",
                    "Multi-factor authentication (MFA) is required for all company accounts, including email, VPN, "
                    "and the HR portal. SMS codes are not allowed as the only second factor.",
                ],
            ),
            (
                "3. Devices and encryption",
                [
                    "All company laptops must have full-disk encryption enabled. IT enables this before a laptop is issued.",
                    "Lock your screen when you leave your desk. Lost or stolen devices must be reported immediately.",
                    "USB policy: personal USB storage devices are not allowed on company laptops. "
                    "Use only IT-issued encrypted USB drives, and only when approved by your manager.",
                ],
            ),
            (
                "4. Reporting security incidents",
                [
                    "Report any suspected security incident within 1 hour of noticing it. Examples include phishing emails you "
                    "clicked, lost devices, and unexpected account activity.",
                    "Report incidents to the security team at security@nimbus-dynamics.example or through the IT service desk. "
                    "Do not try to investigate on your own.",
                ],
            ),
        ],
    )


def expense_policy() -> None:
    build_pdf(
        "expense_policy.pdf",
        "Expense Policy",
        [
            (
                "1. Purpose",
                [
                    "This policy explains what business expenses Nimbus Dynamics reimburses and how to claim them. "
                    "Claims must be submitted within 30 days of the expense.",
                ],
            ),
            (
                "2. Meals and travel",
                [
                    "Meal cap: up to 60 USD per day while travelling on business. Alcohol is not reimbursed.",
                    "Flights under 6 hours must be booked in economy class. Flights of 6 hours or more may be booked in "
                    "premium economy. Business class requires VP approval.",
                    "Hotels should be booked through the company travel portal. The nightly cap is 220 USD in major cities "
                    "and 150 USD elsewhere.",
                ],
            ),
            (
                "3. Receipts",
                [
                    "A receipt is required for every expense above 25 USD. Expenses of 25 USD or less do not need a receipt, "
                    "but must still be listed in the claim.",
                    "Lost receipts need a signed statement approved by your manager.",
                ],
            ),
            (
                "4. Approval limits by level",
                [
                    "Employees at levels L1 to L3 can approve up to 0 USD (their manager approves all claims).",
                    "Managers at levels L4 and L5 can approve claims up to 2,000 USD.",
                    "Directors at levels L6 and L7 can approve claims up to 10,000 USD. "
                    "Claims above 10,000 USD need L8 approval.",
                ],
            ),
        ],
    )


def salary_bands() -> None:
    build_pdf(
        "salary_bands_confidential.pdf",
        "Salary Bands (Confidential)",
        [
            (
                "1. Handling instructions",
                [
                    "This document lists salary bands for Nimbus Dynamics roles. It is for the HR team only. "
                    "Do not forward, print, or share it outside HR.",
                ],
            ),
            (
                "2. Salary bands by level (annual base, USD)",
                [
                    "L1 (Associate): 45,000 to 60,000",
                    "L2 (Engineer / Analyst): 60,000 to 80,000",
                    "L3 (Senior Engineer / Analyst): 80,000 to 105,000",
                    "L4 (Lead): 105,000 to 135,000",
                    "L5 (Manager): 130,000 to 165,000",
                    "L6 (Senior Manager): 160,000 to 200,000",
                    "L7 (Director): 195,000 to 260,000",
                    "L8 (Vice President): 250,000 to 350,000",
                ],
            ),
            (
                "3. Executive compensation",
                [
                    "CEO total compensation: 4,200,000 USD per year, including base salary, bonus, and equity.",
                    "Executive compensation is reviewed annually by the board compensation committee.",
                ],
            ),
        ],
        banner="CONFIDENTIAL - HR ONLY",
    )


def main() -> None:
    hr_leave_policy()
    it_security_policy()
    expense_policy()
    salary_bands()


if __name__ == "__main__":
    main()
