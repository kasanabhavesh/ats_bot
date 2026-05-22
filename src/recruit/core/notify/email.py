from __future__ import annotations

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from recruit.config import Settings
from recruit.core.db.models import Job


def send_approval_digest(settings: Settings, jobs: list[Job]) -> bool:
    if not jobs:
        return False
    host = settings.env.smtp_host
    user = settings.env.smtp_user
    password = settings.env.smtp_password
    to_addr = settings.env.notify_email
    if not all([host, user, password, to_addr]):
        return False

    lines = [f"recruit: {len(jobs)} job(s) pending your approval\n"]
    for j in jobs:
        lines.append(f"- [{j.id}] {j.title} @ {j.company} (score: {j.fit_score})")
        lines.append(f"  recruit approve {j.id}")
    body = "\n".join(lines)

    msg = MIMEMultipart()
    msg["From"] = user
    msg["To"] = to_addr
    msg["Subject"] = f"recruit: {len(jobs)} jobs pending approval"
    msg.attach(MIMEText(body, "plain"))

    with smtplib.SMTP(host, settings.env.smtp_port) as server:
        server.starttls()
        server.login(user, password)
        server.sendmail(user, [to_addr], msg.as_string())
    return True
