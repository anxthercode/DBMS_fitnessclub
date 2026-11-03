import asyncio
import smtplib
import ssl
from email.message import EmailMessage

from app.core.errors import DomainError


async def send(settings, email, purpose, token, locale):
    if not settings.smtp_host or not settings.smtp_from:
        raise DomainError("mail_unavailable", 503)
    changed = purpose == "password_changed"
    route = "verify-email" if purpose == "verify" else "reset-password"
    # Fragment tokens do not enter HTTP access logs or referrer headers.
    url = f"{settings.frontend_url.rstrip('/')}/{route}#token={token}"
    ru = locale == "ru"
    subject = (
        ("Пароль изменён" if ru else "Password changed")
        if changed
        else (
            ("Подтвердите электронную почту" if ru else "Verify your email")
            if purpose == "verify"
            else ("Восстановление пароля" if ru else "Reset your password")
        )
    )
    message = EmailMessage()
    message["From"], message["To"] = settings.smtp_from, email
    message["Subject"] = "NORTHSIDE — " + subject
    if changed:
        body = (
            "Пароль вашего аккаунта NORTHSIDE изменён. Все прежние сеансы завершены. "
            "Если вы не меняли пароль, воспользуйтесь восстановлением доступа на сайте клуба."
            if ru
            else "Your NORTHSIDE password has changed. Previous sessions have ended. "
            "If you did not change it, use account recovery on the club website."
        )
        action_url = settings.frontend_url.rstrip("/") + "/login"
        action = "Войти в аккаунт" if ru else "Sign in"
    else:
        duration = (
            ("24 часа" if purpose == "verify" else "1 час")
            if ru
            else ("24 hours" if purpose == "verify" else "1 hour")
        )
        body = (
            f"Откройте ссылку и подтвердите действие. Ссылка действует {duration}, один раз. "
            "Если это были не вы, проигнорируйте письмо."
            if ru
            else f"Open the link to confirm. It is valid for {duration} and can be used once. "
            "If you did not request this, ignore this email."
        )
        action_url = url
        action = (
            ("Подтвердить почту" if ru else "Verify email")
            if purpose == "verify"
            else ("Создать новый пароль" if ru else "Set a new password")
        )
    message.set_content(body + "\n\n" + action_url)
    from html import escape

    message.add_alternative(
        '<!doctype html><html><body style="margin:0;background:#1F2833;color:#D7DDDF;'
        'font-family:Arial,sans-serif;padding:32px"><div style="max-width:560px;margin:auto;'
        'border:1px solid #52616C;padding:32px"><p style="letter-spacing:3px">NORTHSIDE</p>'
        f'<h1 style="font-size:26px">{escape(subject)}</h1>'
        f'<p style="line-height:1.8">{escape(body)}</p>'
        f'<p style="margin:28px 0"><a href="{escape(action_url, quote=True)}" '
        'style="display:inline-block;padding:14px 20px;background:#66FCF1;color:#0B0C10;'
        f'text-decoration:none">{escape(action)}</a></p>'
        '<p style="font-size:12px;line-height:1.7;word-break:break-all">'
        f"{escape(action_url)}</p></div></body></html>",
        subtype="html",
    )

    def deliver():
        context = ssl.create_default_context()
        if settings.smtp_security == "ssl":
            server = smtplib.SMTP_SSL(
                settings.smtp_host, settings.smtp_port, timeout=15, context=context
            )
        else:
            server = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15)
        with server:
            if settings.smtp_security == "starttls":
                server.starttls(context=context)
            if settings.smtp_user:
                server.login(settings.smtp_user, settings.smtp_password.get_secret_value())
            server.send_message(message)

    try:
        await asyncio.to_thread(deliver)
    except (OSError, smtplib.SMTPException) as exc:
        raise DomainError("mail_unavailable", 503) from exc
