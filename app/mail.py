"""Send CRM IGW Bounce and other mails using config."""
import logging
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Tuple

from app.config import config

logger = logging.getLogger(__name__)


def _get_crm_igw_bounce_config():
    return config.get("mail", {}).get("crm_igw_bounce", {})


def _get_smtp_config():
    m = config.get("mail", {})
    return {
        "host": m.get("smtp_host") or "",
        "port": int(m.get("smtp_port") or 587),
        "user": m.get("smtp_user") or "",
        "password": m.get("smtp_password") or "",
        "use_tls": m.get("smtp_use_tls", True),
    }


def send_crm_igw_bounce() -> Tuple[bool, str]:
    """
    Send the CRM IGW Bounce mail using format from config (mail.crm_igw_bounce).
    Returns (success, message).
    """
    cfg = _get_crm_igw_bounce_config()
    if not cfg:
        return False, "Mail format not configured (mail.crm_igw_bounce in config)."
    from_addr = cfg.get("from", "").strip()
    to_addr = cfg.get("to", "").strip()
    cc_addr = cfg.get("cc", "").strip()
    subject = (cfg.get("subject") or "").strip()
    body = (cfg.get("body") or "").strip()
    if not from_addr or not to_addr:
        return False, "Mail from/to not configured."
    cc_list = [a.strip() for a in cc_addr.split(";") if a.strip()] if cc_addr else []

    smtp = _get_smtp_config()
    if not smtp["host"]:
        logger.info(
            "CRM IGW Bounce mail not sent (no SMTP): From=%s To=%s CC=%s Subject=%s",
            from_addr, to_addr, cc_list, subject,
        )
        return (
            False,
            "SMTP not configured. Set mail.smtp_host (and smtp_user/smtp_password if needed) in config to send. "
            "Mail format is saved in config."
        )

    msg = MIMEMultipart()
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg["Subject"] = subject
    if cc_list:
        msg["Cc"] = ", ".join(cc_list)
    msg.attach(MIMEText(body, "plain", "utf-8"))

    to_send = [a.strip() for a in to_addr.split(",") if a.strip()]
    to_send.extend(cc_list)

    try:
        if smtp["use_tls"]:
            with smtplib.SMTP(smtp["host"], smtp["port"]) as server:
                server.starttls()
                if smtp["user"]:
                    server.login(smtp["user"], smtp["password"])
                server.sendmail(from_addr, to_send, msg.as_string())
        else:
            with smtplib.SMTP(smtp["host"], smtp["port"]) as server:
                if smtp["user"]:
                    server.login(smtp["user"], smtp["password"])
                server.sendmail(from_addr, to_send, msg.as_string())
        logger.info("CRM IGW Bounce mail sent to %s", to_addr)
        return True, "CRM IGW Bounce mail sent."
    except Exception as e:
        logger.exception("CRM IGW Bounce mail failed")
        return False, str(e)
