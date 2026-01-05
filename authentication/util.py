import os
import smtplib
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from functools import lru_cache

from django.contrib.staticfiles import finders
from django.core.mail import EmailMessage
from core import settings

import threading


class EmailThread(threading.Thread):

    def __init__(self, email):
        self.email = email
        self.email.content_subtype = 'html'
        threading.Thread.__init__(self)

    def run(self):
        self.email.send(fail_silently=False)


class Util:
    @staticmethod
    def send_email(data):
        # email = EmailMessage(
        #     subject=data['email_subject'], body=data['email_body'], to=[data['to_email']])
        # EmailThread(email).start()

        msg = MIMEMultipart()

        EMAIL_HOST = settings.EMAIL_HOST
        EMAIL_HOST_USER = settings.EMAIL_HOST_USER
        EMAIL_HOST_PASSWORD = settings.EMAIL_HOST_PASSWORD

        # condition

        EMAIL_PORT = 587
        sent_from = EMAIL_HOST_USER
        to = data['to_email']

        msg['From'] = sent_from
        msg['To'] = to
        msg['Subject'] = data['email_subject']

        part2 = MIMEText(data['email_body'], 'html')
        msg.attach(part2)

        @lru_cache()
        def logo():
            with open(finders.find('img/email-logo.png'), 'rb') as f:
                logo_data = f.read()
            logo = MIMEImage(logo_data)
            logo.add_header('Content-ID', '<logo>')
            return logo
        try:
            msg.attach(logo())
        except:
            pass
        msg = msg.as_string()

        smtpObj = smtplib.SMTP(EMAIL_HOST, EMAIL_PORT)
        smtpObj.starttls()
        smtpObj.login(EMAIL_HOST_USER, EMAIL_HOST_PASSWORD)
        # smtpObj.send_message(msg)
        smtpObj.sendmail(EMAIL_HOST_USER, to, msg)
