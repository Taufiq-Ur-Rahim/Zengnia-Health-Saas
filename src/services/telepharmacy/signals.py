from django.contrib.contenttypes.models import ContentType
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
from django.core.mail import send_mail
from django.conf import settings
from .models import PrescriptionRequest, PrescriptionOrder
from ..billing.models import Payment
from ..finance.models import Charge, Transaction
from ...core.bll import fee_transaction_seller, fee_payment_processing


@receiver(post_save, sender=PrescriptionRequest)
def handle_prescription_request_status_change(sender, instance, created, **kwargs):
    """
    Handle status changes for prescription requests
    """
    if not created:
        # Request was submitted to pharmacy
        if instance.status == 'pending' and instance.tracker.has_changed('status'):
            send_pharmacy_notification(instance)


        # Request completed
        elif instance.status in ['fulfilled', 'rejected'] and instance.tracker.has_changed('status'):
            send_status_update_notification(instance)


def send_pharmacy_notification(prescription_request):
    """Notify pharmacy about new prescription request"""
    subject = f"New Prescription Request #{prescription_request.id}"
    message = f"""
    New prescription request received from Dr. {prescription_request.encounter.doctor.user.get_full_name()}

    Patient: {prescription_request.encounter.patient.get_full_name()}
    Priority: {prescription_request.get_priority_display()}
    Items: {prescription_request.items.count()} prescriptions

    Please review the request in the pharmacy dashboard.
    """

    # Send to pharmacy email or pharmacy staff
    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        [prescription_request.pharmacy.user.email],
        fail_silently=False,
    )


def send_status_update_notification(prescription_request):
    """Notify doctor and patient about request status change"""
    subject = f"Prescription Request #{prescription_request.id} - {prescription_request.get_status_display()}"
    message = f"""
    Your prescription request has been {prescription_request.get_status_display().lower()}.

    Request Details:
    - Pharmacy: {prescription_request.pharmacy.name}
    - Status: {prescription_request.get_status_display()}
    - Reviewed by: {prescription_request.reviewed_by.user.get_full_name() if prescription_request.reviewed_by else 'N/A'}
    """

    recipients = [
        prescription_request.encounter.doctor.user.email,
        prescription_request.encounter.patient.email
    ]

    send_mail(
        subject,
        message,
        settings.DEFAULT_FROM_EMAIL,
        recipients,
        fail_silently=False,
    )


def calculate_order_amounts_and_charges_on_completion(order):
    owner = order.pharmacy.user
    Charge.objects.create(
        user=owner,
        content_type=ContentType.objects.get_for_model(order), content_object=order,
        object_id=order.id, fee_amount=fee_transaction_seller(order.total_amount),
        fee_type="transaction_fee", status="init", description=f"Transaction Fees on Order {order.pk}"
    )
    Charge.objects.create(
        user=owner,
        content_type=ContentType.objects.get_for_model(order), content_object=order,
        object_id=order.id, fee_amount=fee_payment_processing(order.total_amount),
        fee_type="payment_processing", status="init", description=f"Transaction Fees on Order {order.pk}"
    )

    # ADD AMOUNTS TO VENDOR | BE CAREFUL HERE | WRONG HERE - DUE TO WRONG CALCULATION
    Transaction.objects.create(
        user=owner, amount=order.sub_total, transaction_type="deposit",
        description="Order Completed and amounts added to wallet", status="completed"
    )

    # DEDUCT CHARGES
    # pay_un_paid_charges(order.vendor)

#
# @receiver(post_save, sender=PrescriptionOrder)
# def on_order_save(sender, instance, created, **kwargs):
#     if created:
#         pass
#
#     # ON ORDER COMPLETED OR DELIVERY
#     if instance.status in ['completed', 'delivery', 'delivered']:
#         if instance.status in ["delivered", "completed"]:
#             calculate_order_amounts_and_charges_on_completion(instance)
#             # notify_vendor_and_buyer_on_order_completion(instance)
#         #
#         else:
#             instance.order.order_status = "delivery"
#             instance.order.save()
#             # notify_buyer_on_order_delivery(instance)
#
#     # ON ORDER CANCEL
#     # if instance.order_status == "cancelled":
#     #     recalculate_order(instance)
#     #     notify_buyer_on_order_cancelled(instance)


