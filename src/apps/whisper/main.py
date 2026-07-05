from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from notifications.signals import notify

import mailchimp_transactional as MailchimpTransactional
from mailchimp_transactional.api_client import ApiClientError

from core.settings import EMAIL_HOST_USER, MAILCHIMP_FROM_EMAIL, MAILCHIMP_API_KEY
# from src.apps.whisper.fcm.utils import FireBaseMessage


class NotificationService:

    def __init__(self, heading, description, obj=None, recipient_list=None):
        if recipient_list is None:
            recipient_list = []

        self.recipient_list = recipient_list
        self.heading = heading
        self.obj = obj
        self.description = description

    def send_email_notification_smtp(self, template, context):
        email_list = []
        for user in self.recipient_list:
            email_list.append(user.email)

        if email_list:
            try:
                context = context
                html_message = render_to_string(template, context)
                plain_message = strip_tags(html_message)
                from_email = EMAIL_HOST_USER

                send_mail(self.heading, plain_message, from_email, email_list, html_message=html_message)
            except Exception as e:
                print(e)

    def send_email_notification(self, template, context):
        mailchimp = MailchimpTransactional.Client(MAILCHIMP_API_KEY)
        email_list = []
        for user in self.recipient_list:
            email_list.append({"email": user.email})

        if email_list:
            try:

                message = {
                    "from_email": MAILCHIMP_FROM_EMAIL,
                    "subject": self.heading,
                    "to": email_list,
                    "global_merge_vars": [{"name": self.heading, "content": self.description}],
                    "template_name": template,
                    "html": render_to_string(template, context)
                }

                response = mailchimp.messages.send({"message": message})
            except ApiClientError as error:
                print('An exception occurred: {}'.format(error.text))     

    def send_app_notification(self, actor):
        for user in self.recipient_list:
            notify.send(actor, recipient=user, verb=self.heading, description=self.description, object=self.obj)

    def send_sms_notification(self):
        pass

    # def send_push_notification(self, user=None):
    #
    #     def sent_to_devices(user_devices):
    #         # push_notifications = FireBaseMessage(self.heading, self.description)
    #         for _devices in user_devices:
    #             push_notifications.sent_message_single(_devices)
    #
    #     if user:
    #         devices = user.fcmdevice_set.filter(active=True)
    #         sent_to_devices(devices)
    #     else:
    #         for user in self.recipient_list:
    #             sent_to_devices(user.fcmdevice_set.filter(active=True))

