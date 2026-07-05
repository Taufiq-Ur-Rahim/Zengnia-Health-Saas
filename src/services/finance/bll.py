from django.contrib.contenttypes.models import ContentType

from src.core.bll import fee_payment_processing, fee_transaction_seller
from src.services.finance.models import Transaction, Charge


def withdrawal_balance_calculation(withdrawal):
    if withdrawal.status == 'accepted':
        transaction = Transaction(
            user=withdrawal.user,
            amount=withdrawal.amount,
            transaction_type='withdrawal',
            description=f'Withdrawal of {withdrawal.amount} completed successfully'
        )
        transaction.save()


def calculate_order_amounts_and_charges_on_completion(invoice):
    """
    Handles financial postings after payment success.
    Works for:
      - Pharmacist Consultation (service_type = '3')
      - Prescription Order (service_type = '2')
      - Doctor Appointment Consultation (service_type = '1')
    """

    related_object = None
    receiver = None

    # 1️⃣ Detect consultation/order from invoice
    if invoice.service_type == "3" and invoice.pharmacist_consultation_id:
        from src.services.consultations.models import PharmacistConsultation
        related_object = PharmacistConsultation.objects.filter(id=invoice.pharmacist_consultation_id).first()
        receiver = related_object.pharmacist.user if related_object else None

    elif invoice.service_type == "2" and invoice.prescription_order_id:
        from src.services.telepharmacy.models import PrescriptionOrder
        related_object = PrescriptionOrder.objects.filter(id=invoice.prescription_order_id).first()
        receiver = related_object.pharmacy.user if related_object else None

    elif invoice.service_type == "1" and invoice.doctor_consultation_id:
        from src.services.consultations.models import AppointmentConsultation
        related_object = AppointmentConsultation.objects.filter(id=invoice.doctor_consultation_id).first()
        receiver = related_object.doctor.user if related_object else None

    if not related_object or not receiver:
        return

    # 2️⃣ Create Charges
    Charge.objects.create(
        user=invoice.organization.owned_by,
        content_type=ContentType.objects.get_for_model(related_object),
        object_id=related_object.id,
        content_object=related_object,
        fee_amount=fee_transaction_seller(invoice.total_amount),
        fee_type="transaction_fee",
        status="init",
        description=f"Transaction fee on {invoice.get_service_type_display()} #{related_object.pk}",
    )

    Charge.objects.create(
        user=invoice.organization.owned_by,
        content_type=ContentType.objects.get_for_model(related_object),
        object_id=related_object.id,
        content_object=related_object,
        fee_amount=fee_payment_processing(invoice.total_amount),
        fee_type="payment_processing",
        status="init",
        description=f"Payment processing fee on {invoice.get_service_type_display()} #{related_object.pk}",
    )

    # 3️⃣ Add Deposit to Receiver Wallet
    Transaction.objects.create(
        user=invoice.organization.owned_by,
        amount=invoice.subtotal,  # before fees
        transaction_type="deposit",
        description=f"{invoice.get_service_type_display()} completed — funds deposited",
        status="completed",
    )

    # 4️⃣ Deduct unpaid charges
    pay_un_paid_charges(invoice.organization.owned_by)


def pay_un_paid_charges(user):
    """Deduct all unpaid charges from a user's wallet automatically."""
    charges = Charge.objects.filter(status__in=['init', 'pending'], user=user)
    for charge in charges:
        Transaction.objects.create(
            user=user,
            amount=charge.fee_amount,
            transaction_type="charge",
            description="Unpaid charges deducted",
            status="completed",
        )
        charge.status = "completed"
        charge.save()
