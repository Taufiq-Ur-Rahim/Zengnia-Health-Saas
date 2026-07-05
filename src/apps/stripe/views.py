from datetime import datetime
import stripe
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.paginator import Paginator
from django.http import JsonResponse
from django.urls import reverse, reverse_lazy
from django.utils import timezone
from django.views import View
from django.shortcuts import render, redirect, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator

from core import settings
from .bll import update_price_list, get_coupon, stripe_connect_account_link, stripe_connect_account_create, \
    stripe_subscription_create
from .filters import StripeCustomerFilter, PayoutFilter, TransferFilter, SubscriptionFilter
from .mixins import GenericListViewMixin
from .models import StripeCustomer, Price, Subscription, Payout, Transfer, ExternalAccount, PaymentMethod
from .webhook_core import hooks_view

from django.views.generic import TemplateView, ListView, UpdateView
from datetime import datetime, timezone as dt_timezone
@method_decorator(login_required, name='dispatch')
class SubscriptionListView(View):
    """View to list all subscriptions with proper status handling"""

    def get(self, request, *args, **kwargs):
        try:
            update_price_list()
            # Get user's stripe customer
            stripe_customer = StripeCustomer.objects.get(user=request.user)

            # Get all subscriptions
            subscriptions = Subscription.objects.filter(
                customer=stripe_customer
            ).select_related('price', 'price__product').order_by('-created')

            # Separate active and other subscriptions
            active_subs = subscriptions.filter(status__in=['active', 'trialing', 'past_due', 'unpaid'])
            canceled_subs = subscriptions.filter(status='canceled', end_date__gt=timezone.now())
            available_subs = subscriptions.exclude(status='canceled', end_date__lte=timezone.now())
            incomplete_subs = subscriptions.filter(status__in=['incomplete', 'incomplete_expired'])

            # Get available prices
            all_prices = Price.objects.filter(active=True).exclude(
                id__in=available_subs.values_list('price_id', flat=True)
            ).select_related('product')

            monthly_prices = all_prices.filter(recurring_interval='month')
            yearly_prices = all_prices.filter(recurring_interval='year')

        except StripeCustomer.DoesNotExist:
            # User doesn't have a stripe customer yet
            subscriptions = []
            active_subs = []
            canceled_subs = []
            incomplete_subs = []
            monthly_prices = Price.objects.filter(active=True, recurring_interval='month')
            yearly_prices = Price.objects.filter(active=True, recurring_interval='year')

        context = {
            'subscriptions': subscriptions,
            'active_subs': active_subs,
            'canceled_subs': canceled_subs,
            'incomplete_subs': incomplete_subs,
            'monthly_prices': monthly_prices,
            'yearly_prices': yearly_prices,
        }

        return render(request, 'stripe/subscription_list.html', context)


@method_decorator(login_required, name='dispatch')
class SubscriptionCreateView(View):
    def post(self, request, *args, **kwargs):
        key = request.POST.get('key')

        # VERIFICATIONS
        if not key:
            messages.error(request, "Invalid request")
            return redirect("stripe:subscription_list")

        coupon_id = request.POST.get('coupon')
        coupon = None
        if coupon_id and coupon_id != "null":
            is_fine, coupon = get_coupon(coupon_id)
            if not is_fine:
                messages.error(request, "Coupon not found.")
                return redirect("stripe:subscription_list")

        try:
            user = request.user
            stripe_customer = StripeCustomer.objects.filter(user=user).first()
            if not stripe_customer:
                messages.error(request, 'Please add payment methods first')
                return redirect('stripe:paymentmethod_create')

            # Ensure Stripe customer exists
            if not stripe_customer.customer_id:
                messages.error(request, 'Stripe customer not found')
                return redirect('stripe:stripecustomer_create')

            # Check if user has EVER had this subscription before (including canceled)
            has_ever_subscribed = Subscription.objects.filter(
                customer=stripe_customer,
                price_id=key
            ).exists()

            # Create subscription with appropriate trial logic
            success, message = stripe_subscription_create(
                customer_id=stripe_customer.customer_id,
                customer=stripe_customer,
                key=key,
                coupon_id=coupon_id,
                user=user,
                has_ever_subscribed=has_ever_subscribed
            )

            if success:
                messages.success(request, 'Subscription created successfully!')
            else:
                messages.error(request, f'Subscription failed: {message}')

            return redirect('stripe:subscription_list')

        except stripe.error.StripeError as e:
            error_message = e.error.message if hasattr(e, 'error') else str(e)
            messages.error(request, f"Subscription activation failed: {error_message}")
            return redirect("stripe:subscription_list")

        except Exception as e:
            messages.error(request, f"An error occurred: {str(e)}")
            return redirect("stripe:subscription_list")


# views.py
@method_decorator(login_required, name='dispatch')
class SubscriptionPauseView(View):
    """Pause an active subscription"""

    def post(self, request, *args, **kwargs):
        subscription_id = kwargs.get('subscription_id')

        try:
            subscription = get_object_or_404(
                Subscription,
                subscription_id=subscription_id,
                customer__user=request.user
            )

            # Check if subscription can be paused
            if not subscription.can_be_paused:
                messages.error(request, f"Cannot pause subscription with status: {subscription.status}")
                return redirect("stripe:subscription_list")

            # Pause the subscription in Stripe
            paused_subscription = stripe.Subscription.modify(
                subscription.subscription_id,
                pause_collection={'behavior': 'mark_uncollectible'}
            )

            # Update local status
            subscription.status = 'paused'
            subscription.full_response = paused_subscription
            subscription.save()

            messages.success(request,
                             "Your subscription has been paused. No charges will occur during the pause period.")

        except stripe.error.StripeError as e:
            error_message = e.error.message if hasattr(e, 'error') else str(e)
            messages.error(request, f"Error pausing subscription: {error_message}")

        except Exception as e:
            messages.error(request, "An unexpected error occurred while pausing your subscription.")

        return redirect("stripe:subscription_list")


@method_decorator(login_required, name='dispatch')
class SubscriptionResumeView(View):
    """Resume a paused subscription"""

    def post(self, request, *args, **kwargs):
        subscription_id = kwargs.get('subscription_id')

        try:
            subscription = get_object_or_404(
                Subscription,
                subscription_id=subscription_id,
                customer__user=request.user
            )

            # Check if subscription can be resumed
            if not subscription.can_be_resumed:
                messages.error(request, f"Cannot resume subscription with status: {subscription.status}")
                return redirect("stripe:subscription_list")

            # Resume the subscription in Stripe
            resumed_subscription = stripe.Subscription.modify(
                subscription.subscription_id,
                pause_collection=''  # Remove pause collection
            )
            # Update local status
            subscription.status = resumed_subscription.status
            subscription.full_response = resumed_subscription

            # Update end date based on new billing cycle
            end_ts = getattr(resumed_subscription, "current_period_end", None) or getattr(
                    resumed_subscription, "trial_end", None)

            subscription.end_date = datetime.fromtimestamp(end_ts, tz=dt_timezone.utc)

            subscription.save()

            messages.success(request, "Your subscription has been resumed successfully!")

        except stripe.error.StripeError as e:
            error_message = e.error.message if hasattr(e, 'error') else str(e)
            messages.error(request, f"Error resuming subscription: {error_message}")

        except Exception as e:
            messages.error(request, "An unexpected error occurred while resuming your subscription.")

        return redirect("stripe:subscription_list")


# views.py
@method_decorator(login_required, name='dispatch')
class SubscriptionCancelView(View):
    def post(self, request, *args, **kwargs):
        subscription_id = kwargs.get('subscription_id')

        try:
            subscription = get_object_or_404(
                Subscription,
                subscription_id=subscription_id,
                customer__user=request.user
            )

            # Check if subscription can be canceled
            if subscription.status not in ['active', 'trialing', 'past_due', 'unpaid', 'paused']:
                messages.error(request, f"Cannot cancel subscription with status: {subscription.status}")
                return redirect("stripe:subscription_list")

            # Cancel at period end - can be reactivated
            canceled_subscription = stripe.Subscription.modify(
                subscription.subscription_id,
                cancel_at_period_end=True
            )
            message = "Your subscription has been scheduled for cancellation. You'll have access until the end of your billing period."

            # Update the status in our database
            subscription.status = 'canceled'

            # Safely handle current_period_end
            end_ts = getattr(canceled_subscription, "current_period_end", None) \
                     or getattr(canceled_subscription, "trial_end", None)

            if end_ts:
                subscription.end_date = datetime.fromtimestamp(end_ts, tz=dt_timezone.utc)

            subscription.full_response = canceled_subscription
            subscription.save()

            messages.success(request, message)

        except stripe.error.StripeError as e:
            error_message = e.error.message if hasattr(e, 'error') else str(e)
            messages.error(request, f"Error canceling subscription: {error_message}")

        except Exception as e:
            messages.error(request, f"Unexpected error: {str(e)}")  # 👈 yahan detail show karo debug k liye

        return redirect("stripe:subscription_list")


@method_decorator(login_required, name='dispatch')
class SubscriptionReactivateView(View):
    """Reactivate a canceled subscription"""

    def post(self, request, *args, **kwargs):
        subscription_id = kwargs.get('subscription_id')

        try:
            subscription = get_object_or_404(
                Subscription,
                subscription_id=subscription_id,
                customer__user=request.user,
                status='canceled'
            )

            # Reactivate the subscription in Stripe
            reactivated_subscription = stripe.Subscription.modify(
                subscription.subscription_id,
                cancel_at_period_end=False
            )
            subscription.status = reactivated_subscription.status
            end_ts = getattr(reactivated_subscription, "current_period_end", None) or getattr(reactivated_subscription,
                                                                                              "trial_end", None)
            subscription.end_date = datetime.fromtimestamp(end_ts, tz=dt_timezone.utc)
            subscription.full_response = reactivated_subscription
            subscription.save()

            messages.success(request, "Your subscription has been successfully reactivated!")

        except stripe.error.StripeError as e:
            error_message = e.error.message if hasattr(e, 'error') else str(e)
            messages.error(request, f"Error reactivating subscription: {error_message}")

        except Exception as e:
            messages.error(request, "An unexpected error occurred while reactivating your subscription.")

        return redirect("stripe:subscription_list")


@method_decorator(login_required, name='dispatch')
class SubscriptionRetryPaymentView(View):
    """Retry payment for past_due or unpaid subscriptions"""

    def post(self, request, *args, **kwargs):
        subscription_id = kwargs.get('subscription_id')

        try:
            subscription = get_object_or_404(
                Subscription,
                subscription_id=subscription_id,
                customer__user=request.user,
                status__in=['past_due', 'unpaid']
            )

            # For past_due/unpaid, we need to update the payment method
            # Redirect to payment method update page
            messages.info(request, "Please update your payment method to resolve the payment issue.")
            return redirect('stripe:payment-methods-list')

        except Exception as e:
            messages.error(request, "An error occurred while processing your request.")

        return redirect("stripe:subscription_list")


@method_decorator(login_required, name='dispatch')
class SubscriptionCompletePaymentView(View):
    """Complete payment for incomplete subscriptions"""

    def get(self, request, *args, **kwargs):
        subscription_id = kwargs.get('subscription_id')

        try:
            subscription = get_object_or_404(
                Subscription,
                subscription_id=subscription_id,
                customer__user=request.user,
                status='incomplete'
            )

            # Retrieve the subscription from Stripe to get the latest payment intent
            stripe_subscription = stripe.Subscription.retrieve(subscription_id)

            if hasattr(stripe_subscription, 'latest_invoice') and stripe_subscription.latest_invoice:
                invoice = stripe.Invoice.retrieve(stripe_subscription.latest_invoice)

                if hasattr(invoice, 'payment_intent') and invoice.payment_intent:
                    # Redirect to payment completion page
                    context = {
                        'subscription': subscription,
                        'payment_intent_client_secret': invoice.payment_intent,
                        'stripe_publishable_key': settings.STRIPE_PUBLIC_TEST_KEY if not settings.ENVIRONMENT == 'server' else settings.STRIPE_PUBLIC_LIVE_KEY
                    }
                    return render(request, 'stripe/complete_payment.html', context)

            messages.error(request, "Unable to retrieve payment information.")

        except Exception as e:
            messages.error(request, "An error occurred while processing your request.")

        return redirect("stripe:subscription_list")


""" STRIPE CUSTOMER AND PAYMENT METHOD VIEWS FOR STRIPE -------------------------------------------------------------------------------------- """


@method_decorator(login_required, name='dispatch')
class PaymentMethodListView(View):
    """View to list all payment methods"""

    def get(self, request, *args, **kwargs):
        try:
            stripe_customer = StripeCustomer.objects.get(user=request.user)
            payment_methods = stripe_customer.get_payment_methods()

            # Sync with Stripe to ensure we have the latest data
            stripe_customer.sync_payment_methods_from_stripe()
            payment_methods = stripe_customer.get_payment_methods()

            if settings.ENVIRONMENT == 'server':
                publishable_key = settings.STRIPE_PUBLIC_LIVE_KEY
            else:
                publishable_key = settings.STRIPE_PUBLIC_TEST_KEY

            return render(request, "stripe/paymentmethod_list.html", {
                "payment_methods": payment_methods,
                "stripe_publishable_key": publishable_key,
                "stripe_customer": stripe_customer
            })
        except StripeCustomer.DoesNotExist:
            return render(request, "stripe/paymentmethod_list.html")


@method_decorator(login_required, name='dispatch')
class PaymentMethodCreateView(View):
    """
    Creates a Stripe customer (if needed) and saves a payment method.
    Handles both customer creation and payment method attachment in one view.
    """

    def get(self, request, *args, **kwargs):
        # Get or create Stripe customer
        stripe_customer, created = StripeCustomer.objects.get_or_create(user=request.user)

        # Create Stripe Customer if not exists
        if not stripe_customer.customer_id:
            try:
                customer = stripe.Customer.create(
                    email=request.user.email,
                    name=request.user.get_full_name() or request.user.username,
                    metadata={
                        'user_id': str(request.user.id),
                        'username': request.user.username
                    }
                )
                stripe_customer.customer_id = customer.id
                stripe_customer.customer_full_response = customer
                stripe_customer.created = timezone.now()
                stripe_customer.save()
            except stripe.error.StripeError as e:
                # Handle Stripe errors
                messages.error(request, f"Error creating customer: {str(e)}")
                return redirect('stripe:paymentmethod_list')

        # Create a SetupIntent to save card for future use
        try:
            setup_intent = stripe.SetupIntent.create(
                customer=stripe_customer.customer_id,
                usage='off_session',  # Allow payments without customer being present
                metadata={
                    'user_id': str(request.user.id),
                    'purpose': 'initial_payment_method'
                }
            )
        except stripe.error.StripeError as e:
            messages.error(request, f"Error creating payment setup: {str(e)}")
            return redirect('stripe:paymentmethod_list')

            # Get the appropriate publishable key
        if settings.ENVIRONMENT == 'server':
            publishable_key = settings.STRIPE_PUBLIC_LIVE_KEY
        else:
            publishable_key = settings.STRIPE_PUBLIC_TEST_KEY

        return render(request, "stripe/paymentmethod_create.html", {
            "client_secret": setup_intent.client_secret,
            "stripe_publishable_key": publishable_key,
            "stripe_customer": stripe_customer,
            "is_new_customer": created or not stripe_customer.customer_id
        })

    def post(self, request, *args, **kwargs):
        """
        Handle the SetupIntent completion from the frontend
        """
        import json

        try:
            data = json.loads(request.body)
            payment_method_id = data.get("payment_method")

            if not payment_method_id:
                return JsonResponse({"success": False, "error": "No payment method provided."})

            # Get the customer
            stripe_customer = StripeCustomer.objects.get(user=request.user)

            if not stripe_customer.customer_id:
                return JsonResponse({"success": False, "error": "Customer not found."})

            # Attach the payment method to the customer
            pm = stripe.PaymentMethod.attach(
                payment_method_id,
                customer=stripe_customer.customer_id
            )

            # Set as default payment method
            stripe.Customer.modify(
                stripe_customer.customer_id,
                invoice_settings={"default_payment_method": payment_method_id}
            )

            # Update our StripeCustomer model
            stripe_customer.default_payment_method_id = payment_method_id
            stripe_customer.payment_method_full_response = pm
            stripe_customer.save()

            # Also create/update the PaymentMethod model if it exists
            try:
                from .models import PaymentMethod  # Import here to avoid circular imports

                # Create or update the PaymentMethod record
                payment_method, created = PaymentMethod.objects.update_or_create(
                    payment_method_id=payment_method_id,
                    stripe_customer=stripe_customer,
                    defaults={
                        'is_default': True,
                        'card_type': pm.card.brand,
                        'last4': pm.card.last4,
                        'exp_month': pm.card.exp_month,
                        'exp_year': pm.card.exp_year,
                        'fingerprint': pm.card.fingerprint,
                        'billing_name': pm.billing_details.name,
                        'billing_email': pm.billing_details.email,
                        'billing_phone': pm.billing_details.phone,
                        'address_line1': pm.billing_details.address.line1 if pm.billing_details.address else None,
                        'address_line2': pm.billing_details.address.line2 if pm.billing_details.address else None,
                        'address_city': pm.billing_details.address.city if pm.billing_details.address else None,
                        'address_state': pm.billing_details.address.state if pm.billing_details.address else None,
                        'address_country': pm.billing_details.address.country if pm.billing_details.address else None,
                        'address_zip': pm.billing_details.address.postal_code if pm.billing_details.address else None,
                        'full_response': pm,
                    }
                )
                if created:
                    messages.success(request, "New Payment method created successfully.")
                else:
                    messages.success(request, "Payment method updated successfully.")

            except ImportError:
                # PaymentMethod model not available yet, but that's OK
                pass
            except Exception as e:
                print(e)

            return JsonResponse({"success": True, "message": "Payment method added successfully."})

        except stripe.error.StripeError as e:
            return JsonResponse({"success": False, "error": f"Stripe error: {str(e)}"})
        except StripeCustomer.DoesNotExist:
            return JsonResponse({"success": False, "error": "Customer not found."})
        except Exception as e:
            return JsonResponse({"success": False, "error": f"Unexpected error: {str(e)}"})


@method_decorator(login_required, name='dispatch')
class PaymentMethodSetDefaultView(View):
    """View to set a payment method as default"""

    def post(self, request, *args, **kwargs):
        try:
            payment_method_id = kwargs.get('payment_method_id')
            stripe_customer = StripeCustomer.objects.get(user=request.user)

            # Update in Stripe
            stripe.Customer.modify(
                stripe_customer.customer_id,
                invoice_settings={"default_payment_method": payment_method_id}
            )

            # Update in our database
            payment_method = PaymentMethod.objects.get(
                payment_method_id=payment_method_id,
                stripe_customer=stripe_customer
            )
            payment_method.is_default = True
            payment_method.save()

            # Update the StripeCustomer model
            stripe_customer.default_payment_method_id = payment_method_id
            stripe_customer.save()

            messages.success(request, "Default payment method updated successfully.")
            return redirect('stripe:payment-methods-list')

        except (StripeCustomer.DoesNotExist, PaymentMethod.DoesNotExist):
            messages.error(request, "Payment method not found.")
            return redirect('stripe:payment-methods-list')
        except Exception as e:
            messages.error(request, f"Error updating default payment method: {str(e)}")
            return redirect('stripe:payment-methods-list')


@method_decorator(login_required, name='dispatch')
class PaymentMethodDeleteView(View):
    """View to delete a payment method"""

    def post(self, request, *args, **kwargs):
        try:
            payment_method_id = kwargs.get('payment_method_id')
            stripe_customer = StripeCustomer.objects.get(user=request.user)

            # Check if this is the default payment method
            payment_method = PaymentMethod.objects.get(
                payment_method_id=payment_method_id,
                stripe_customer=stripe_customer
            )

            if payment_method.is_default:
                messages.error(request,
                               "Cannot delete the default payment method. Please set another payment method as default first.")
                return redirect('stripe:payment-methods-list')

            # Detach from Stripe
            stripe.PaymentMethod.detach(payment_method_id)

            # Delete from our database
            payment_method.delete()

            messages.success(request, "Payment method deleted successfully.")
            return redirect('stripe:payment-methods-list')

        except (StripeCustomer.DoesNotExist, PaymentMethod.DoesNotExist):
            messages.error(request, "Payment method not found.")
            return redirect('stripe:payment-methods-list')
        except Exception as e:
            messages.error(request, f"Error deleting payment method: {str(e)}")
            return redirect('stripe:payment-methods-list')


@method_decorator(login_required, name='dispatch')
class PaymentMethodCompleteView(View):
    """Called after the frontend submits the SetupIntent result"""

    def post(self, request, *args, **kwargs):
        import json
        data = json.loads(request.body)
        payment_method_id = data.get("payment_method")
        name_on_card = data.get("name_on_card")  # Get the name on card

        if not payment_method_id:
            return JsonResponse({"success": False, "error": "No payment method provided."})

        try:
            stripe_customer = StripeCustomer.objects.get(user=request.user)

            # Attach the payment method to the customer
            pm = stripe.PaymentMethod.attach(
                payment_method_id,
                customer=stripe_customer.customer_id
            )

            # Update billing details with the name on card if provided
            if name_on_card:
                stripe.PaymentMethod.modify(
                    payment_method_id,
                    billing_details={'name': name_on_card}
                )

            # Update our database
            stripe_customer.update_or_create_payment_method(pm)

            return JsonResponse({"success": True})
        except StripeCustomer.DoesNotExist:
            return JsonResponse({"success": False, "error": "Stripe customer not found."})
        except Exception as e:
            return JsonResponse({"success": False, "error": str(e)})


""" ADMIN ---------------------------------------------------------------------------------------------------------- """


class SubscriptionCustomerUpdateView(UpdateView):
    model = StripeCustomer
    fields = ['user']

    def get_success_url(self):
        return reverse_lazy('organization:shop_detail', kwargs={'pk': self.object.organization.pk})


class PackagesView(TemplateView):
    template_name = 'stripe/packages.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['prices'] = Price.objects.filter(product__active=True)
        return context


""" Connect Wallets VIEWS FOR STRIPE -------------------------------------------------------------------------------------- """


class ConnectAccountView(LoginRequiredMixin, TemplateView):
    template_name = 'stripe/connect_account.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        wallet = self.request.user.get_user_wallet()

        if wallet.is_stripe_connected():
            external_accounts = ExternalAccount.objects.filter(user=self.request.user)

            context['external_accounts'] = external_accounts
            context['connect_available_balance'] = wallet.connect_available_balance
            context['connect_pending_balance'] = wallet.connect_pending_balance
            context['connect_available_balance_currency'] = wallet.connect_available_balance_currency
            context['connect_pending_balance_currency'] = wallet.connect_pending_balance_currency

        return context


class ConnectWalletView(View):

    def get(self, request, *args, **kwargs):
        # if not request.user.country:
        #     messages.error(request, 'You have not provided your country, kindly update your first')
        #     return redirect("vendor:account_change")

        return render(request, 'stripe/connect_wallet.html')


class ConnectWalletCreateView(View):

    def get(self, request, *args, **kwargs):
        user = request.user

        # Show warning message if user already connected wallet
        if user.is_stripe_connected():
            messages.warning(request, 'You have already connected your wallet')
            return redirect(request.META.get('HTTP_REFERER'))

        error, account = stripe_connect_account_create(user)

        # Show error message if error occurred
        if error:
            messages.error(request, error)
            return redirect(request.META.get('HTTP_REFERER'))

        # Successfully connected wallet
        messages.success(request, 'Your wallet has been connected successfully')
        return redirect(request.META.get('HTTP_REFERER'))


class ConnectWalletVisitView(View):

    def get(self, request, *args, **kwargs):
        user = request.user
        wallet = user.get_user_wallet()

        # Show warning message if user ie not connected
        if not user.is_stripe_connected():
            messages.warning(request, 'You have not connected your wallet')
            return redirect(request.META.get('HTTP_REFERER'))

        error, url = stripe_connect_account_link(wallet.stripe_account_id)

        # Show error message if error occurred
        if error:
            messages.error(request, error)
            return redirect(request.META.get('HTTP_REFERER'))

        # Successfully connected wallet
        return redirect(url)


""" Transactional VIEWS FOR STRIPE -------------------------------------------------------------------------------------- """


class PayoutListView(GenericListViewMixin):
    model = Payout
    filter_class = PayoutFilter

    def get_queryset(self):
        return self.model.objects.filter(user=self.request.user)


class TransferListView(GenericListViewMixin):
    model = Transfer
    filter_class = TransferFilter

    def get_queryset(self):
        return self.model.objects.filter(user=self.request.user)


""" WEBHOOK -------------------------------------------------------------------------------------------------------- """


@method_decorator(csrf_exempt, name='dispatch')
class StripeWebHook(View):
    def post(self, request, *args, **kwargs):
        return hooks_view(request)
