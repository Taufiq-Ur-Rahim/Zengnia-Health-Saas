import stripe
from core import settings
from django.http import HttpResponse

if settings.ENVIRONMENT == 'server':
    STRIPE_SECRET_KEY = settings.STRIPE_SECRET_LIVE_KEY
    STRIPE_WEBHOOK_SECRET = settings.STRIPE_WEBHOOK_SECRET_LIVE_KEY
else:
    STRIPE_SECRET_KEY = settings.STRIPE_SECRET_TEST_KEY
    STRIPE_WEBHOOK_SECRET = settings.STRIPE_WEBHOOK_SECRET_TEST_KEY

from .webhooks_bll import (
    webhook_subscription_created,
    webhook_subscription_deleted, webhook_subscription_updated
)

""" HOOKS LOGIC ---------------------------------------------------------------------------------------------------- """


class WebhookControl:

    def __init__(self, event, event_type, data):
        self.event = event
        self.event_type = event_type
        self.data = data

    def command_control(self):

        command = self.event_type.split('.')[0]
        sub_command = self.event_type.split('.')[1] or None

        if command == 'customer':
            self.hooks_customer() if sub_command != "subscription" else self.hooks_subscription()

        elif command == 'subscription_schedule':
            self.hooks_subscription_schedule()

        elif command == 'refund':
            self.hooks_refund()

    def hooks_customer(self):
        if self.event_type == 'customer.created':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'customer.deleted':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'customer.updated':
            print(f"HOOK -> {self.event_type}")

    def hooks_subscription(self):
        if self.event_type == 'customer.subscription.created':
            print(f"HOOK -> {self.event_type}")
            webhook_subscription_created(self.event, self.data)

        elif self.event_type == 'customer.subscription.updated':
            print(f"HOOK -> {self.event_type}")
            webhook_subscription_updated(self.event, self.data)

        elif self.event_type == 'customer.subscription.deleted':
            print(f"HOOK -> {self.event_type}")
            webhook_subscription_deleted(self.event, self.data)

        elif self.event_type == 'customer.subscription.paused':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'customer.subscription.pending_update_applied':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'customer.subscription.pending_update_expired':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'customer.subscription.resumed':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'customer.subscription.trial_will_end':
            print(f"HOOK -> {self.event_type}")

    def hooks_subscription_schedule(self):
        if self.event_type == 'subscription_schedule.aborted':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'subscription_schedule.canceled':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'subscription_schedule.completed':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'subscription_schedule.created':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'subscription_schedule.expiring':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'subscription_schedule.released':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'subscription_schedule.updated':
            print(f"HOOK -> {self.event_type}")

    def hooks_refund(self):
        if self.event_type == 'refund.created':
            print(f"HOOK -> {self.event_type}")

        elif self.event_type == 'refund.updated':
            print(f"HOOK -> {self.event_type}")


""" HOOKS  -------------------------------------------------------------------------------------------------------- """


def hooks_view(request):
    stripe.api_key = STRIPE_SECRET_KEY
    endpoint_secret = STRIPE_WEBHOOK_SECRET
    payload = request.body
    sig_header = request.META['HTTP_STRIPE_SIGNATURE']

    try:

        event = stripe.Webhook.construct_event(payload=payload, sig_header=sig_header, secret=endpoint_secret)
        webhook_control = WebhookControl(event, event['type'], event['data'])
        webhook_control.command_control()
        return HttpResponse(status=200)

    except ValueError as e:
        error = e
    except stripe.error.SignatureVerificationError as e:
        error = e
    except Exception as e:
        error = e

    print("------------------- ERROR IN HOOK -------------------")
    print(error)
    print()
    return HttpResponse(status=400)
