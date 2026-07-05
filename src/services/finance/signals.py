from django.db.models.signals import post_save
from django.dispatch import receiver

from src.services.finance.bll import withdrawal_balance_calculation
from src.services.finance.models import Charge, Transaction, Wallet, Withdrawal
from src.services.users.models import User

from decimal import Decimal


@receiver(post_save, sender=Transaction)
def transaction_save_post(sender, instance, created, **kwargs):
    wallet = instance.user.get_user_wallet()

    if instance.transaction_type in ["deposit", "refund"]:
        if instance.status == "completed":
            # Update balances
            wallet.balance_available += instance.amount
            wallet.total_deposits += instance.amount
            wallet.total_amounts += instance.amount
            wallet.save()

    elif instance.transaction_type == "withdrawal":
        if instance.status == "completed":
            wallet.balance_available -= instance.amount
            wallet.total_withdrawals += instance.amount
            wallet.total_amounts -= instance.amount
            wallet.save()

    elif instance.transaction_type == "charge":
        if instance.status == "completed":
            wallet.balance_available -= instance.amount
            wallet.total_earnings -= instance.amount  # treat charge as expense
            wallet.save()


@receiver(post_save, sender=Charge)
def on_charge_save(sender, instance, created, **kwargs):
    wallet = instance.user.get_user_wallet()

    if instance.status == "init":
        wallet.outstanding_charges += instance.fee_amount
        wallet.save()

    elif instance.status == "completed":
        wallet.outstanding_charges -= instance.fee_amount
        wallet.total_earnings -= instance.fee_amount  # reduce earnings by charges
        wallet.save()

    elif instance.status == "pending":
        pass


""" OTHERS """


@receiver(post_save, sender=User)
def create_vendor_wallet(sender, instance, created, **kwargs):
    if created:
        Wallet.objects.create(user=instance)
    Wallet.objects.get_or_create(user=instance)


@receiver(post_save, sender=Withdrawal)
def withdrawal_post(sender, instance, created, **kwargs):
    if created:
        pass
    else:
        withdrawal_balance_calculation(instance)
