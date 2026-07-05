from .models import Application


def get_or_create_application():
    applications = Application.objects.all()
    return applications[0] if applications else Application.objects.create()


def get_action_urls(instance, user, include_create=False):
    """
    Returns action URLs (update, delete, detail) dynamically
    based on instance metadata and allowed actions declared on the model.
    """
    model_meta = instance._meta
    app_label = model_meta.app_label
    model_name = model_meta.model_name
    allowed_actions = getattr(instance, "allowed_actions", ["update", "delete", "detail"])

    route_base = f"{app_label}:{model_name}"

    action_urls = {}

    if "update" in allowed_actions and (user.role == "owner" or user.has_perm(f"{app_label}.change_{model_name}")):
        action_urls["update"] = f"{route_base}_update"

    if "delete" in allowed_actions and (user.role == "owner" or user.has_perm(f"{app_label}.delete_{model_name}")):
        action_urls["delete"] = f"{route_base}_delete"

    if "detail" in allowed_actions:
        action_urls["detail"] = f"{route_base}_detail"

    if "list" in allowed_actions:
        action_urls["list"] = f"{route_base}_list"

    if "modal_detail" in allowed_actions:
        action_urls["modal_detail"] = f"{route_base}_modal_detail"

    if include_create and (user.role == "owner" or user.has_perm(f"{app_label}.add_{model_name}")):
        action_urls["create"] = f"{route_base}_create"

    return action_urls


import decimal
from datetime import datetime, timedelta
from decimal import Decimal

PRODUCT_LISTING_FEE = Decimal("0.20")  # 20 cents
PRODUCT_LISTING_DAYS = 30
TRANSACTION_FEE = Decimal("6.5")  # 6.5%
PAYMENT_PROCESSING = Decimal("4")  # 4%
DEPOSIT_FEE = Decimal("0.065")
CURRENCY_CONVERSION = Decimal("2.5")  # 2.5%
VAT_PROCESSING = Decimal("4")  # 4%
VAT_SELLER_CHARGES = Decimal("23")  # 23%
ORDER_WAIT_DAYS = 30
BUYER_SERVICE_CHARGES = Decimal("10")  # 10%


""" 
AREA: SHIPMENT ----------------------------------
FUNC: means a procedure to defined something
FEE : means some type of charges or calculations
-------------------------------------------------
"""
""" FUNCTIONS ------------------------------- """


def func_service_charges(amount):
    return fee_transaction_seller(amount) + fee_payment_processing(amount)


""" 
AREA: PAYMENT PROCESSING ------------------------
FUNC: means a procedure to defined something
FEE : means some type of charges or calculations
-------------------------------------------------
"""
""" FEES ------------------------------------ """


def fee_transaction_seller(amount):
    return amount * TRANSACTION_FEE / Decimal(100)

def fee_payment_processing(amount):
    return amount * PAYMENT_PROCESSING / Decimal(100)

def fee_transaction_buyer(amount):
    return amount * BUYER_SERVICE_CHARGES / Decimal(100)

def fee_deposit(amount):
    return amount * DEPOSIT_FEE / Decimal(100)

def fee_currency_conversion(amount):
    return amount * CURRENCY_CONVERSION / Decimal(100)

def fee_vat_processing(amount):
    return amount * VAT_PROCESSING / Decimal(100)

def fee_vat_seller_charges(amount):
    return amount * VAT_SELLER_CHARGES / Decimal(100)



""" 
AREA: LISTING -----------------------------------
FUNC: means a procedure to defined something
FEE : means some type of charges or calculations
-------------------------------------------------
"""
""" FEE ------------------------------------- """


def fee_product_listing():
    return PRODUCT_LISTING_FEE


""" FUNCTIONS ------------------------------- """


def func_product_listing_days():
    return PRODUCT_LISTING_DAYS


def func_product_listing_date(start_date_time):
    return start_date_time + timedelta(days=func_product_listing_days())


""" OTHER ----------------------------------- """


def convert_cents_to_decimal(amount_in_cents):
    return decimal.Decimal(amount_in_cents) / 100
