from django.dispatch import receiver, Signal

amount_initialized_to_wallet = Signal()


@receiver(amount_initialized_to_wallet)
def handle_amount_initialized_to_wallet(sender, **kwargs):
    pass
