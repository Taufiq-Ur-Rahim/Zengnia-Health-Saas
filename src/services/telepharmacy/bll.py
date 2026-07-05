from datetime import timedelta, datetime

from django.db import transaction
from django.core.exceptions import ValidationError
from decimal import Decimal

from django.utils import timezone

from src.services.consultations.models import PharmacistConsultation
from src.services.telepharmacy.models import PrescriptionOrderItem, DrugInventory, PrescriptionOrder


def create_prescription_order_from_request(prescription_request, order_type='pickup'):
    """
    Create a complete PrescriptionOrder from a PrescriptionRequest
    Only include available drugs in the order
    """
    try:
        # Use atomic block for the entire operation
        with transaction.atomic():
            # Validate request - allow both pending and processing states
            if prescription_request.status not in ['pending', 'processing']:
                raise ValidationError("Can only create orders from pending or processing requests")

            if hasattr(prescription_request, 'prescription_order'):
                raise ValidationError("Order already exists for this request")

            # Create the order
            order = PrescriptionOrder.objects.create(
                prescription_request=prescription_request,
                pharmacy=prescription_request.pharmacy,
                order_type=order_type,
                status='received',
                priority=prescription_request.priority,
                request_type='new',
                payment_status='pending'
            )

            # Process each request item - only create order items for available drugs
            available_items_count = 0
            for request_item in prescription_request.items.all():
                if process_request_item(order, request_item):
                    available_items_count += 1

            # If no items are available, cancel the order
            if available_items_count == 0:
                order.status = 'cancelled'
                order.save()
                prescription_request.status = 'rejected'
                prescription_request.save()
                raise ValidationError("No medications available for this prescription request")

            # Update order totals
            update_order_totals(order)

            # Update request status based on availability
            if available_items_count == prescription_request.items.count():
                prescription_request.status = 'fulfilled'
            else:
                prescription_request.status = 'partial'  # Some items available, some not
            prescription_request.save()

            return order

    except ValidationError:
        # Re-raise validation errors
        raise
    except Exception as e:
        # Log the error and re-raise
        print(f"Error creating prescription order: {e}")
        raise ValidationError(f"Failed to create order: {str(e)}")


def process_request_item(order, request_item):
    """
    Process individual request item
    Returns True if item was added to order (available), False if not available
    """
    try:
        # Try to find the exact drug with sufficient stock
        quantity = request_item.prescription.quantity

        drug = DrugInventory.objects.get(
            pharmacy=order.pharmacy,
            drug=request_item.prescription.medicine,
            is_active=True,
            current_stock__gte=quantity
        )

        # Create order item for available drug
        create_order_item(order, request_item, drug, quantity)

        # Update request item status to available
        request_item.status = 'available'
        request_item.save()

        return True

    except DrugInventory.DoesNotExist:
        # Drug not available - mark as unavailable but don't create order item
        request_item.status = 'unavailable'
        request_item.save()
        return False

    except Exception as e:
        # Handle other exceptions - mark as unavailable
        print(f"Error processing request item: {e}")
        request_item.status = 'unavailable'
        request_item.save()
        return False


def create_order_item(order, request_item, drug, quantity):
    """Create an order item for available drugs only"""
    try:
        # Validate quantity
        if quantity <= 0:
            raise ValidationError(f"Invalid quantity {quantity} for drug {drug.drug_name}")

        # Double-check we have enough stock
        if drug.current_stock < quantity:
            raise ValidationError(f"Insufficient stock for {drug.drug_name}")

        # Calculate total price
        total_price = quantity * drug.selling_price

        order_item = PrescriptionOrderItem.objects.create(
            order=order,
            prescription_item=request_item,
            drug=drug,
            quantity=quantity,
            unit_price=drug.selling_price,
            total_price=total_price,
            status='available'
        )

        # Update inventory
        update_inventory(drug, quantity)

        return order_item

    except Exception as e:
        print(f"Error creating order item: {e}")
        # If we can't create the order item, mark the request item as unavailable
        request_item.status = 'unavailable'
        request_item.save()
        raise


def update_inventory(drug, quantity_used):
    """Update drug inventory after order creation"""
    try:
        if drug.current_stock >= quantity_used:
            drug.current_stock -= quantity_used
            drug.save()

            # Check if need to reorder
            if drug.current_stock <= drug.reorder_level:
                generate_reorder_alert(drug)
        else:
            raise ValidationError(
                f"Insufficient stock for {drug.drug_name}. Needed: {quantity_used}, Available: {drug.current_stock}")

    except Exception as e:
        print(f"Error updating inventory: {e}")
        raise


def update_order_totals(order):
    """Update order subtotal and total amounts - only includes available items"""
    try:
        items = order.items.all()  # Only available items are in the order now

        order.subtotal = sum(item.total_price for item in items if item.total_price is not None)
        order.tax_amount = order.subtotal * Decimal('0.08')
        order.discount_amount = calculate_discounts(order)
        order.total_amount = order.subtotal + order.tax_amount - order.discount_amount
        order.save()

    except Exception as e:
        print(f"Error updating order totals: {e}")
        order.subtotal = Decimal('0.00')
        order.tax_amount = Decimal('0.00')
        order.discount_amount = Decimal('0.00')
        order.total_amount = Decimal('0.00')
        order.save()


def calculate_discounts(order):
    """Calculate any applicable discounts"""
    try:
        return Decimal('0.00')
    except:
        return Decimal('0.00')


def generate_reorder_alert(drug):
    """Generate reorder alert for low stock"""
    try:
        print(
            f"ALERT: Low stock for {drug.drug_name}. Current: {drug.current_stock}, Reorder level: {drug.reorder_level}")
    except:
        pass



def generate_available_slots(date, pharmacy_timing, availability, pharmacist):
    """Generate available time slots considering all constraints"""
    slots = []
    current_time = timezone.now()

    # Combine date with time
    start_datetime = timezone.make_aware(datetime.combine(
        date, max(pharmacy_timing.open_time, availability.start_time)
    ))
    end_datetime = timezone.make_aware(datetime.combine(
        date, min(pharmacy_timing.close_time, availability.end_time)
    ))

    # Generate slots based on appointment duration
    current_slot = start_datetime
    while current_slot + timedelta(minutes=pharmacist.appointment_duration) <= end_datetime:
        slot_end = current_slot + timedelta(minutes=pharmacist.appointment_duration)

        # Check if slot is in the future and available
        if current_slot > current_time and is_slot_available(pharmacist, current_slot, slot_end):
            slots.append({
                'start': current_slot.strftime('%Y-%m-%d %H:%M'),
                'end': slot_end.strftime('%Y-%m-%d %H:%M'),
                'display': current_slot.strftime('%I:%M %p') + ' - ' + slot_end.strftime('%I:%M %p')
            })

        current_slot += timedelta(minutes=pharmacist.appointment_duration + pharmacist.buffer_time)

    return slots


def is_slot_available(pharmacist, start_time, end_time):
    """Check if a time slot is available (no conflicts)"""
    # Check for existing consultations
    conflicting_consultations = PharmacistConsultation.objects.filter(
        pharmacist=pharmacist.user,
        consultation_date__lt=end_time,
        consultation_date__gte=start_time - timedelta(minutes=pharmacist.buffer_time),
        status__in=['scheduled', 'live']
    )

    return not conflicting_consultations.exists()


