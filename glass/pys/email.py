"""
Send e-mails through SMTP.
"""

from __future__ import annotations

def send_email(to_email: str, subject: str, html_msg: str, date: str) -> int:
    """
    Send an HTML e-mail with the SMTP account configured in
    ``glass.fire.cons.email`` (keys ``HOST``, ``USER``, ``PASSWORD``, ``PORT``).

    Parameters
    ----------
    to_email : str
        Recipient address.
    subject : str
        Message subject.
    html_msg : str
        Message body in HTML.
    date : str
        Value of the ``Date`` header (RFC 2822 format, e.g. from
        ``email.utils.formatdate()``).

    Returns
    -------
    int
        ``1`` if the message was sent, ``-1`` if the SMTP login failed and ``0``
        if sending failed.
    """

    import smtplib, ssl
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart
    from glass.fire.cons.email import con_email

    ep = con_email()

    HOST     = ep["HOST"]
    USER     = ep["USER"]
    PASSWORD = ep["PASSWORD"]
    PORT     = ep["PORT"]

    # Create message
    message = MIMEMultipart("alternative")
    message["Subject"] = subject
    message["From"] = USER
    message["To"] = to_email
    message["Date"] = date

    # Turn these into plain/html MIMEText objects
    textmessage = MIMEText(html_msg, 'html')

    # Add HTML part to MIMEmultipart message
    message.attach(textmessage)

    ctx = ssl.create_default_context()

    with smtplib.SMTP(HOST, int(PORT)) as server:
        server.ehlo()
        server.starttls(context=ctx)

        try:
            server.login(USER, PASSWORD)
        except:
            return -1
        
        try:
            server.sendmail(USER, to_email, message.as_string())
        except:
            return 0
        
        server.quit()
        
        return 1

