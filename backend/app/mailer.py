"""SMTP 邮件发送（每日简报）。"""
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from . import config


def send_email(to: str, subject: str, html: str) -> None:
    if not config.SMTP_HOST or not config.SMTP_FROM:
        raise ValueError("未配置 SMTP（SMTP_HOST/SMTP_FROM），请在 .env 中填写")

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = config.SMTP_FROM
    msg["To"] = to
    msg.attach(MIMEText(html, "html", "utf-8"))

    if config.SMTP_SSL:
        server = smtplib.SMTP_SSL(config.SMTP_HOST, config.SMTP_PORT)
    else:
        server = smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT)

    try:
        if config.SMTP_USER:
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
        server.sendmail(config.SMTP_FROM, [to], msg.as_string())
    finally:
        server.quit()
