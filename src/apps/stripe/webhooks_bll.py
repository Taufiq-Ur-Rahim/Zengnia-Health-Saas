from .helpers import get_date_time
from .models import (
    Price, StripeCustomer, Subscription
)
from .notifier import (
    notify_subscriptions_updated
)
""" HELPERS """


""" SUBSCRIPTIONS -------------------------------------------------------------------------------------------------- """


def subscription_local_update_from_webhooks(data, update=True):
    """
    update local database from webhooks response
    webhooks > customer.subscription.created > customer.subscription.updated
    """
    data = data['object']
    customer_id = data['customer']
    subscription_id = data['id']
    price = Price.objects.filter(id=data['items']['data'][0]['price']['id'])

    # Find customer
    try:
        customer = StripeCustomer.objects.get(customer_id=customer_id)
    except StripeCustomer.DoesNotExist:
        return

    # Find or create subscription
    subscription, created = Subscription.objects.get_or_create(
        subscription_id=subscription_id,
        customer=customer
    )
    # Get Price
    price_id = data['items']['data'][0]['price']['id']
    price = Price.objects.filter(id=price_id).first()

    # Update subscription details
    subscription.stripe_price = price
    subscription.price_id = price_id
    subscription.subscription_status = data['status']
    subscription.subscription_full_response = data
    subscription.subscription_start = get_date_time(data['current_period_start'])
    subscription.subscription_end = get_date_time(data['current_period_end'])
    subscription.created = get_date_time(data['created'])

    # Assign permissions from product
    if price:
        subscription.perm_users = price.product.perm_users
        subscription.perm_branches = price.product.perm_branches
        subscription.perm_products = price.product.perm_products

    subscription.save()

    # notify_subscriptions_updated(subscription)

def webhook_subscription_created(event, data):
    """completed"""
    subscription_local_update_from_webhooks(data)


def webhook_subscription_updated(event, data):
    """completed"""
    subscription_local_update_from_webhooks(data)


def webhook_subscription_deleted(event, data):
    subscription_id = data['object']['id']
    Subscription.objects.filter(subscription_id=subscription_id).delete()