from src.apps.whisper.main import NotificationService
from core.settings import BASE_URL


def notify_subscriptions_created(obj):
    """completed"""

    description = f"You have successfully subscribed to {obj.stripe_price.product.name} package."

    notifier = NotificationService(description, description, obj, [obj.user])
    notifier.send_app_notification()
    notifier.send_email_notification(
        template="saas/emails/subscription_create.html",
        context={'obj': obj, 'user': obj.user, 'description': description}
    )


def notify_on_subscription_activation_failed(user):
    """completed"""

    description = f"Subscription Activation Failed"
    activation_url = f"{BASE_URL}/subscription/missing/"
    notifier = NotificationService(description, description, [user])
    notifier.send_app_notification()
    notifier.send_email_notification(
        template="saas/emails/subscription_create.html",
        context={'user': user, "activation_url": activation_url, 'description': description}
    )


def notify_subscriptions_updated(obj):
    """completed"""

    description = f"Your subscription of {obj.stripe_price.product.name} package has been updated."

    notifier = NotificationService(description, description, obj, [obj.user])
    notifier.send_app_notification()
    notifier.send_email_notification(
        template="saas/emails/subscription_update.html",
        context={'obj': obj, 'user': obj.user, 'description': description}
    )
