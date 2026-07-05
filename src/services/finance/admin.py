# admin.py
from django.contrib import admin
from django.contrib.contenttypes.admin import GenericTabularInline
from .models import (
    Wallet,
    BankAccount,
    PayPalAccount,
    Withdrawal,
    Transaction,
    Charge
)


@admin.register(Wallet)
class WalletAdmin(admin.ModelAdmin):
    list_display = (
        "id", "user", "stripe_account_id", "stripe_is_active",
        "total_amounts", "balance_available", "balance_pending", "created_on"
    )
    search_fields = ("user__email", "user__username", "stripe_account_id")
    list_filter = ("stripe_is_active", "created_on")
    readonly_fields = ("created_on", "updated_on")


@admin.register(BankAccount)
class BankAccountAdmin(admin.ModelAdmin):
    list_display = (
        "id", "user", "account_holder_name", "bank_name",
        "account_type", "iban", "currency", "status", "is_active"
    )
    search_fields = ("account_holder_name", "iban", "user__email")
    list_filter = ("status", "is_active", "account_type", "currency")
    readonly_fields = ("created_on", "updated_on")


@admin.register(PayPalAccount)
class PayPalAccountAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "account_holder_name", "email", "status", "is_active")
    search_fields = ("account_holder_name", "email", "user__email")
    list_filter = ("status", "is_active")
    readonly_fields = ("created_on", "updated_on")


@admin.register(Withdrawal)
class WithdrawalAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "amount", "withdrawal_type", "status", "created_on")
    search_fields = ("user__email",)
    list_filter = ("withdrawal_type", "status")
    readonly_fields = ("created_on", "updated_on")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "amount", "transaction_type", "status", "created_on")
    search_fields = ("user__email",)
    list_filter = ("transaction_type", "status")
    readonly_fields = ("created_on", "updated_on")


@admin.register(Charge)
class ChargeAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "fee_type", "fee_amount", "currency", "status", "created_on")
    search_fields = ("user__email", "fee_type")
    list_filter = ("fee_type", "status", "currency", "is_active")
    readonly_fields = ("created_on", "updated_on")
