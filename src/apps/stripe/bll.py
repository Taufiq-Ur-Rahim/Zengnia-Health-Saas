import time
from datetime import datetime, timezone as dt_timezone

import pytz
import stripe
from django.utils import timezone

from .dll import ExternalAccountDLL, BalanceDLL
from .notifier import notify_subscriptions_created
from ...core.bll import convert_cents_to_decimal

# from core.settings import STRIPE_SECRET_KEY, STRIPE_PUBLIC_KEY

STRIPE_SECRET_KEY = 'sk_test_51LC794Js59MkLRK8jKm97MecFP4dwcOrxfetIXefvByCaodNGQ1qNdKqaxVBZGD1aW9VTBh69W73T1Ox7LtByRpy00nRXonBff'
STRIPE_PUBLIC_KEY = 'pk_test_51LC794Js59MkLRK8UJYuCYvMfQCKhCZT5jZFWUysYcO8p1wOY5Y3YOmIV2yWy4XIwDWNYBgS55BMnSjYOEiGRfB200r2WIVPW6'
from .helpers import get_date_time, get_full_url
from .models import Product, Price, StripeCustomer, Subscription

stripe.api_key = STRIPE_SECRET_KEY

""" SUBSCRIPTION BLL ----------------------------------------------------------------------------------------------- """
""" PACKAGES - PRODUCTS - PRICES ETC """


def get_permissions(metadata):
    branches = 0
    users = 0
    products = 0

    if metadata:
        branches = metadata.get('branches')
        users = metadata.get('users')
        products = metadata.get('products')

        if branches and users and products:
            try:

                branches = int(branches)
                users = int(users)
                products = int(products)

            except Exception as e:
                print(e)

    return branches, users, products


# TESTED - REQUIRED - DATA
def get_price_list():
    try:
        prices = stripe.Price.list()
        price_list = []

        for price in prices:
            price_list.append(price)

        return True, price_list
    except stripe.error.StripeError as e:
        message = e
    except Exception as e:
        message = e

    return False, message


# TESTED - REQUIRED - DATA
def get_plan_list():
    plans = stripe.Plan.list()
    plan_list = []

    for plan in plans:
        plan_list.append(plan)

    return plan_list


# TESTED - REQUIRED - DATA
def get_product_list():
    message = ""

    try:

        products = stripe.Product.list()
        print("Products Are", products)
        product_list = []

        for product in products:
            product_list.append(product)

        return True, product_list

    except stripe.error.StripeError as e:
        message = e
    except Exception as e:
        message = e

    return False, message


# TESTED - REQUIRED - DATA
def update_product_list():
    print("\n PRODUCT LIST")
    success, obj = get_product_list()
    branches_allowed = 0
    users_allowed = 0
    products_allowed = 0

    if success:
        for product in obj:
            product_id = product.get('id')
            product_name = product.get('name')
            product_image = product.get('images')[0] if product.get('images') else None
            product_description = product.get('description')
            product_default_price = product.get('default_price')
            product_metadata = product.get('metadata')

            branches_allowed, users_allowed, products_allowed = get_permissions(product_metadata)

            product_features = product.get('features')
            timestamp = product.get('created')
            naive_datetime = datetime.fromtimestamp(timestamp)
            timezone = pytz.UTC
            product_created = naive_datetime.replace(tzinfo=timezone)

            if product_features:
                product_features = product_features
            else:
                product_features = None

            product_obj = Product.objects.filter(id=product_id)
            if not product_obj:
                product_obj = Product.objects.create(
                    id=product_id,
                    name=product_name,
                    image=product_image,
                    description=product_description,
                    default_price=product_default_price,
                    metadata=product_metadata,
                    active=True,
                    created=product_created,
                    features=product_features
                )
                product_obj.save()
                print("Product saved with ID: ", product_id)
            else:
                product_obj = product_obj[0]
                product_obj.name = product_name
                product_obj.image = product_image
                product_obj.description = product_description
                product_obj.default_price = product_default_price
                product_obj.metadata = product_metadata
                product_obj.perm_branches = branches_allowed or 0
                product_obj.perm_users = users_allowed or 0
                product_obj.perm_products = products_allowed or 0
                product_obj.active = True
                product_obj.created = product_created
                product_obj.full_response = product
                product_obj.features = product_features
                product_obj.save()
                print("Product already exists with ID: " + product_id, " - updated.")
    else:
        print(obj)


# TESTED - REQUIRED - DATA
def update_price_list():
    update_product_list()

    print("\n PRICE LIST")
    success, obj = get_price_list()
    print("S Print For Check recurring", obj)

    if success:
        for price in obj:
            print("S Print For Check recurring", price)

            recurring = price.get('recurring')
            price_recurring = recurring
            price_recurring_interval = recurring.get('interval')
            price_recurring_interval_count = recurring.get('interval_count')
            price_interval_usage_type = recurring.get('usage_type')

            price_id = price.get('id')
            price_unit_amount = price.get('unit_amount')
            price_currency = price.get('currency')
            price_product = price.get('product')
            price_metadata = price.get('metadata')
            price_full_response = price.get('full_response')
            price_type = price.get('type')
            price_active = price.get('active')

            timestamp = price.get('created')
            naive_datetime = datetime.fromtimestamp(timestamp)
            timezone = pytz.UTC
            price_created = naive_datetime.replace(tzinfo=timezone)

            price_object = Price.objects.filter(id=price_id)
            product = Product.objects.filter(id=price_product)

            # IF PRODUCT AVAILABLE
            if not product:
                print(f"Product {product} is missing - so price for this will be skipped.")
                continue

            # IF PRICE AVAILABLE
            if price_object:
                price_object = price_object[0]
                price_object.unit_amount = price_unit_amount
                price_object.currency = price_currency
                price_object.metadata = price_metadata
                price_object.active = price_active
                price_object.recurring = price_recurring
                price_object.recurring_interval = price_recurring_interval
                price_object.recurring_interval_count = price_recurring_interval_count
                price_object.recurring_usage_type = price_interval_usage_type
                price_object.created = price_created
                price_object.type = price_type
                price_object.full_response = price
                price_object.save()

                print("Price already exists with ID: " + price_id, " - updated.")
            else:
                price_obj = Price.objects.create(
                    id=price_id,
                    unit_amount=price_unit_amount,
                    currency=price_currency,
                    product=product[0],
                    metadata=price_metadata,
                    active=price_active,
                    recurring=price_recurring,
                    recurring_interval=price_recurring_interval,
                    recurring_interval_count=price_recurring_interval_count,
                    recurring_usage_type=price_interval_usage_type,
                    created=price_created,
                    type=price_type,
                    full_response=price,

                )
                print("Price saved with ID: ", price_id)
    else:
        print(obj)


""" COUPANS """


def get_coupon(coupon_id):
    try:
        coupon = stripe.Coupon.retrieve(coupon_id)
        return True, coupon
    except stripe.error.StripeError as e:
        is_fine = False
        error_message = e
    except Exception as e:
        is_fine = False
        error_message = e

    return is_fine, error_message


""" SUBSCRIPTION API CALLS """


def stripe_subscription_create(customer_id, customer, key, coupon_id, user, has_ever_subscribed=False):
    # FIRST: Check if user already has an active subscription for this price
    existing_active = Subscription.objects.filter(
        customer=customer,
        price_id=key,
        status__in=['active', 'trialing', 'past_due', 'unpaid', 'paused']
    ).exists()

    if existing_active:
        return False, "You already have an active subscription for this plan."

    # Get the price object to check category
    price_obj = Price.objects.filter(id=key).first()
    if not price_obj:
        return False, "Invalid price ID"

    subscription_params = {
        'customer': customer_id,
        'items': [{'price': key}],
        'expand': ['latest_invoice.payment_intent']
    }

    if coupon_id:
        subscription_params['coupon'] = coupon_id

    # Check if user has ever subscribed to this CATEGORY (not just specific price)
    has_ever_subscribed_to_category = Subscription.objects.filter(
        customer=customer,
        price__subscription_category=price_obj.subscription_category
    ).exists()

    # Determine trial eligibility
    if has_ever_subscribed_to_category:
        # User has subscribed to this category before - no trial
        subscription_params['trial_end'] = 'now'
    else:
        # First-time subscriber to this category - give 14-day trial
        trial_end_timestamp = int(time.time()) + 14 * 24 * 60 * 60
        subscription_params['trial_end'] = trial_end_timestamp

    try:
        # Create subscription in Stripe
        subscription = stripe.Subscription.create(**subscription_params)

        # Extract fields for your model
        status = subscription.status
        start_ts = getattr(subscription, "start_date", None)
        end_ts = getattr(subscription, "current_period_end", None) or getattr(subscription, "trial_end", None)
        created_ts = getattr(subscription, "created", None)

        start_date = datetime.fromtimestamp(start_ts, tz=dt_timezone.utc) if start_ts else None
        end_date = datetime.fromtimestamp(end_ts, tz=dt_timezone.utc) if end_ts else None
        created = datetime.fromtimestamp(created_ts, tz=dt_timezone.utc) if created_ts else None

        # Save or update in DB
        sub_obj, created = Subscription.objects.update_or_create(
            subscription_id=subscription.id,
            defaults={
                'customer': customer,
                'price': price_obj,
                'start_date': start_date,
                'end_date': end_date,
                'status': status,
                'full_response': subscription,
                'created': created,
            }
        )

        return True, "Subscription created successfully."

    except stripe.error.StripeError as e:
        return False, f"Stripe error: {str(e)}"
    except Exception as e:
        return False, f"Unexpected error: {str(e)}"


# TESTED - REQUIRED - DATA
def stripe_subscription_retrieve(id):
    try:
        subscription = stripe.Subscription.retrieve(id)
        return True, subscription
    except stripe.error.StripeError as e:
        message = e
    except Exception as e:
        message = e

    return False, message


""" SUBSCRIPTION LOCAL FUNCTIONS"""


def update_subscription_record(id):
    success, obj = stripe_subscription_retrieve(id)

    if success:
        customer_id = obj.get('customer')
        subscription_id = obj.get('id')

        try:
            customer = StripeCustomer.objects.get(customer_id=customer_id)
        except StripeCustomer.DoesNotExist:
            return False, None

        subscription, created = Subscription.objects.get_or_create(
            subscription_id=subscription_id,
            customer=customer
        )

        price_id = obj['items']['data'][0]['price']['id']
        price = Price.objects.filter(id=price_id).first()

        subscription.stripe_price = price
        subscription.price_id = price_id
        subscription.subscription_status = obj['status']
        subscription.subscription_start = get_date_time(obj['current_period_start'])
        subscription.subscription_end = get_date_time(obj['current_period_end'])
        subscription.created = get_date_time(obj['created'])
        subscription.subscription_full_response = obj

        if price:
            subscription.perm_users = price.product.perm_users
            subscription.perm_branches = price.product.perm_branches
            subscription.perm_products = price.product.perm_products

        subscription.save()
        return True, subscription

    return False, None


""" CUSTOMER BLL --------------------------------------------------------------------------------------------------- """
""" CUSTOMER API CALLS """


# TODO: LATER
def stripe_customer_create(user):
    """completed"""
    try:

        customer = stripe.Customer.create(

            email=user.email,
            name=user,
            description=user.get_full_name(),
            metadata={
                'user_username': user.username,
                'user_id': user.id,
            }
        )

        return True, customer
    except stripe.error.StripeError as e:
        message = e
    except Exception as e:
        message = e

    return False, message


""" STRIPE CONNECT ------------------------------------------------------------------------------------------------- """
""" CONNECT API CALLS """


# TESTED - REQUIRED - CONNECT
def stripe_connect_account_create(user):
    error = ""
    account = None

    if not user.country:
        return "User doesn't have any country selected", None

    try:

        account = stripe.Account.create(
            type='express', country=user.country.short_name, email=user.email,
        )
        wallet = user.get_user_wallet()
        wallet.stripe_account_id = account.id
        wallet.stripe_description = account
        wallet.stripe_account_country = user.country.short_name
        wallet.stripe_account_email = user.email
        wallet.stripe_account_type = "express"
        wallet.save()

    except stripe.error.StripeError as e:
        error = e
    except Exception as e:
        error = e

    return error, account


# TESTED - REQUIRED - CONNECT
def stripe_connect_account_link(connect_account_id):
    error = ""
    url = None

    try:

        refresh_url = get_full_url('stripe:connect-wallet')
        return_url = get_full_url('stripe:connect-wallet')

        account_link = stripe.AccountLink.create(
            account=connect_account_id,
            refresh_url=refresh_url,
            return_url=return_url,
            type="account_onboarding",
        )

        url = account_link['url']

    except stripe.error.StripeError as e:
        error = e
    except Exception as e:
        error = e

    return error, url


# TESTED - REQUIRED - CONNECT
def get_connect_wallet_balance(user):
    user_wallet = user.get_user_wallet()
    connect_account_id = user_wallet.stripe_account_id

    if not connect_account_id:
        return "User doesn't have any connect account", None

    if not user.is_stripe_account_active():
        return "User doesn't have a verified connect account", None

    error = ""
    balance = None

    try:
        balance = stripe.Balance.retrieve(stripe_account=connect_account_id)
        available_balance = convert_cents_to_decimal(balance['available'][0]['amount'])
        available_balance_currency = balance['available'][0]['currency']
        pending_balance = convert_cents_to_decimal(balance['pending'][0]['amount'])
        pending_balance_currency = balance['pending'][0]['currency']

        balance_data = BalanceDLL(
            available_balance=available_balance,
            available_balance_currency=available_balance_currency,
            pending_balance=pending_balance,
            pending_balance_currency=pending_balance_currency
        )

        user_wallet.connect_available_balance = balance_data.available_balance
        user_wallet.connect_pending_balance = balance_data.pending_balance
        user_wallet.connect_available_balance_currency = balance_data.available_balance_currency
        user_wallet.connect_pending_balance_currency = balance_data.pending_balance_currency
        user_wallet.save()

        return error, balance_data
    except stripe.error.StripeError as e:
        # Handle error
        error = e
    except Exception as e:
        error = e

    return error, balance


# TESTED - REQUIRED - CONNECT
def stripe_payout_to_connect_account(user, amount, destination_id=None):
    """need verification"""
    error = ""
    payout = None

    user_wallet = user.get_user_wallet()
    connect_account_id = user_wallet.stripe_account_id

    if not user.is_stripe_account_active():
        return "User doesn't have a verified connect account", None

    try:
        payout = stripe.Payout.create(
            amount=amount * 100,
            currency="eur",
            stripe_account=connect_account_id,
        )
    except stripe.error.StripeError as e:
        error = e
    except Exception as e:
        error = e

    return error, payout


# TESTED - REQUIRED - CONNECT
def stripe_transfer_to_connect_account(user, amount):
    from src.apps.stripe.models import Transfer, Product, Price, StripeCustomer

    """need verification"""
    success = False
    message = ""
    obj = None

    user_wallet = user.get_user_wallet()
    connect_account_id = user_wallet.stripe_account_id
    amount = int(amount)

    if not amount:
        return False, "Amount is required"

    if amount > user.get_available_balance():
        return False, "Insufficient balance"

    if not user.is_stripe_account_active():
        return False, "User doesn't have a verified connect account"

    try:
        transfer = stripe.Transfer.create(
            amount=amount * 100,
            currency="eur",
            destination=connect_account_id,
        )

        obj = Transfer.objects.create(
            id=transfer.get('id'),
            user=user,
            amount=amount,
            currency=transfer.get('currency'),
            description=transfer.get('description'),
            destination=transfer.get('destination'),
            destination_payment=transfer.get('destination_payment'),
            source_type=transfer.get('source_type'),
            metadata=transfer.get('metadata'),
            created=timezone.now(),
            full_response=transfer,
        )
        success = True

        # NOTIFY
        # notify_transfer_created(obj)
        return success, obj

    except stripe.error.StripeError as e:
        message = e
    except Exception as e:
        message = e

    return success, message


# TODO: REMOVE > this function later (not required)
def get_external_accounts_from_stripe(user):
    """completed"""

    stripe_connect_account_id = user.get_user_wallet().stripe_account_id
    if not stripe_connect_account_id:
        return None

    response = stripe.Account.list_external_accounts(account=stripe_connect_account_id)
    external_accounts = []

    data = response.get('data', [])

    for account_data in data:
        external_account = ExternalAccountDLL(account_data)
        external_accounts.append(external_account)

    return external_accounts
