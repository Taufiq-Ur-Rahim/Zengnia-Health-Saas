from json import loads

from django.core.exceptions import PermissionDenied
from django.core.serializers.json import DjangoJSONEncoder
from django.db import transaction
from django.forms import model_to_dict
from django.template import loader
from django.http import HttpResponse, JsonResponse
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse
from django.views import View
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from src.apps.stripe.models import StripeCustomer, Subscription
from src.core.forms import get_dynamic_crispy_form
from src.services.users.models import User


class CustomPermissionMixin:
    permission_prefix = ''
    permission_action = ''

    def get_permission_name(self):
        # noinspection PyUnresolved References
        return f'{self.permission_prefix}.{self.permission_action}_{self.model._meta.model_name}'

    def check_permission(self, user):
        permission_name = self.get_permission_name()
        if permission_name:
            if not user.has_perm(permission_name):
                raise PermissionDenied("You do not have permission to access this.")

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            from django.contrib.auth.views import redirect_to_login
            return redirect_to_login(request.get_full_path())

        if not request.user.is_superuser:
            try:
                self.check_permission(request.user)
            except PermissionDenied:
                template = loader.get_template('403.html')
                return HttpResponse(template.render({}, request), status=403)
        return super().dispatch(request, *args, **kwargs)


class AjaxCRUDView(View):
    model = None
    form_class = None
    redirect_url = None
    redirect_kwargs = None

    def get_form_class(self):
        if self.form_class:
            return self.form_class

        if self.model is None:
            raise ValueError("You must set the model or form_class attribute.")

        return get_dynamic_crispy_form(self.model)

    def get_object(self):
        return get_object_or_404(self.model, pk=self.kwargs['pk'])

    def get_redirect_url(self, instance):
        if self.redirect_url:
            kwargs = self.redirect_kwargs or {}
            kwargs.setdefault('pk', instance.pk)
            return reverse(self.redirect_url, kwargs=kwargs)
        return None

    def post_additional_data(self, instance):
        """Hook to modify the instance before saving."""
        pass

    @transaction.atomic
    def post(self, request, *args, **kwargs):
        obj = self.get_object() if 'pk' in kwargs else None
        form_class = self.get_form_class()
        form = form_class(request.POST, request.FILES, instance=obj)

        if form.is_valid():
            instance = form.save(commit=False)
            self.post_additional_data(instance)
            instance.save()
            form.save_m2m()
            return self.handle_success(instance)
        return self.handle_error(form)

    def handle_success(self, instance):
        redirect_url = self.get_redirect_url(instance)
        return JsonResponse({
            'status': 'success',
            'message': f'{self.model.__name__} saved successfully',
            'id': instance.pk,
            'redirect_url': redirect_url,
        })

    def handle_error(self, form):
        return JsonResponse({
            'status': 'error',
            'error_list': loads(form.errors.as_json()),
            'message': 'Form validation failed',
        }, status=400)


class AjaxDetailView(View):
    model = None  # Must be set

    def get_object(self):
        return get_object_or_404(self.model, pk=self.kwargs['pk'])

    def get(self, request, *args, **kwargs):
        obj = self.get_object()
        fields = obj.get_detail_fields if hasattr(obj, 'get_detail_fields') else [f.name for f in
                                                                                  self.model._meta.fields]
        data = model_to_dict(obj, fields=fields)

        return JsonResponse({
            'status': 'success',
            'data': data
        }, encoder=DjangoJSONEncoder)


"""
    Custom Define Generic Views For facilities and Resources app
"""


class SubscriptionMixin:
    """
    Base mixin to check if user has an active subscription.
    Extend this in specific mixins for Telemedicine, Telepharma, and Medical Billing.
    """
    subscription_type = None  # Should be overridden in child classes

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect('accounts:cross-auth')

        if getattr(request.user, "role", None) == "patient":
            return super().dispatch(request, *args, **kwargs)

        if self.subscription_type is None:
            return super().dispatch(request, *args, **kwargs)

        org_owner = request.user.get_org_owner()
        print(f"[DEBUG] Org owner: {org_owner}")

        stripe_customer = StripeCustomer.objects.filter(user=org_owner).first()
        print(f"[DEBUG] Stripe customer: {stripe_customer}")

        if not stripe_customer:
            print("[DEBUG] No stripe customer found → redirecting to missing subscription.")
            return self._redirect_missing_subscription(request)

        # Get all subscriptions of the requested type
        print(f"[DEBUG] Checking subscriptions for type: {self.subscription_type}")
        subscriptions = Subscription.objects.filter(
            customer=stripe_customer,
            price__subscription_category=self.subscription_type
        )
        print(f"[DEBUG] Found subscriptions: {list(subscriptions.values_list('id', 'status'))}")

        # Check if any subscription has access
        has_access = False
        for subscription in subscriptions:
            print(f"[DEBUG] Checking access for subscription ID {subscription.id} (status={subscription.status})")
            access, details = subscription.has_access()
            print(f"[DEBUG] subscription.has_access() → access={access}, details={details}")
            if access:
                has_access = True
                print("[DEBUG] Access granted by subscription → breaking loop.")
                break

        if not has_access:
            if subscriptions.exists():
                first_sub = subscriptions.first()
                print(f"[DEBUG] Subscriptions exist but no active access. First subscription ID: {first_sub.id}")
                messages.error(
                    request,
                    f'{self.subscription_type} subscription is not active, '
                    f'please check your subscription.'
                )
            else:
                print("[DEBUG] No subscriptions found → redirecting to missing subscription.")
                return self._redirect_missing_subscription(request)

            print("[DEBUG] Redirecting to subscription list page.")
            return redirect("stripe:subscription_list")

        return super().dispatch(request, *args, **kwargs)

    def _redirect_missing_subscription(self, request):
        if request.user.role == "owner":
            messages.error(request, f"Your {self.subscription_type} subscription is missing.")
            return redirect("stripe:subscription_list")
        else:
            messages.error(
                request,
                f'You do not have an active {self.subscription_type} subscription yet. '
                f'Please contact your system admin.'
            )
            return redirect("stripe:subscription-error")


class CustomListViewMixin(CustomPermissionMixin, SubscriptionMixin, ListView):
    permission_action = 'view'
    model = None
    form_class = None
    paginated_items = 20
    filter_class = None
    owner_lookup = None
    doctor_lookup = None
    pharmacist_lookup = None
    patient_lookup = None
    biller_lookup = None

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user

        if user.role == "owner" and getattr(self, "owner_lookup", None):
            return queryset.filter(**{self.owner_lookup: user})

        if user.role == "doctor" and getattr(self, "doctor_lookup", None):
            return queryset.filter(**{self.doctor_lookup: user})

        if user.role == "pharmacist" and getattr(self, "pharmacist_lookup", None):
            return queryset.filter(**{self.pharmacist_lookup: user})

        if user.role == "patient" and getattr(self, "patient_lookup", None):
            return queryset.filter(**{self.patient_lookup: user})

        return queryset

    def get_form_class(self):
        if self.form_class is not None:
            return self.form_class
        if self.model is None:
            raise ValueError("You must set the model attribute before calling get_form_class")
        return get_dynamic_crispy_form(self.model)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        base_queryset = self.get_queryset().order_by('-id')  # deterministic ordering
        sort = self.request.GET.get("sort", "recent")

        if sort == "recent":
            base_queryset = base_queryset.order_by("-id")
        elif sort == "oldest":
            base_queryset = base_queryset.order_by("id")
        else:
            base_queryset = base_queryset.order_by("-id")

        queryset = self.filter_class(self.request.GET, queryset=base_queryset)
        paginator = Paginator(queryset.qs, self.paginated_items)
        page_number = self.request.GET.get('page')
        page_obj = paginator.get_page(page_number)

        form_class = self.get_form_class()
        object_forms = {obj.id: form_class(instance=obj) for obj in page_obj}

        context['form'] = form_class()
        context['filter_form'] = queryset.form
        context['object_list'] = page_obj
        context['object_forms'] = object_forms
        context['model_class'] = self.model
        context['model_verbose_name'] = self.model._meta.verbose_name
        context['current_sort'] = sort
        return context


class CustomDetailViewMixin(CustomPermissionMixin, SubscriptionMixin, DetailView):
    related_object_managers = []
    permission_action = 'view'
    permission_prefix = None
    form_class = None
    owner_lookup = None
    doctor_lookup = None
    pharmacist_lookup = None
    patient_lookup = None
    biller_lookup = None

    def get_object(self):
        user = self.request.user
        pk = self.kwargs.get('pk')
        lookup_attr = f"{user.role}_lookup"
        lookup_field = getattr(self, lookup_attr, None)
        if lookup_field:
            return get_object_or_404(self.model, pk=pk, **{lookup_field: user})
        return get_object_or_404(self.model, pk=pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        context['model_verbose_name'] = self.model._meta.verbose_name.capitalize()
        context['model_verbose_name_plural'] = self.model._meta.verbose_name_plural.capitalize()
        context['update_form'] = self.form_class(instance=self.object) if self.form_class else None

        related_data = {}
        for manager in self.related_object_managers:
            related_name = manager.related_name
            objs, forms, page_obj = manager.get_objects_and_forms(self.object, self.request)

            model_meta = manager.model_class._meta

            related_data[related_name] = {
                'verbose_name': model_meta.verbose_name.capitalize(),
                'verbose_name_plural': model_meta.verbose_name_plural.capitalize(),
                'objects': objs,
                'update_forms': forms,
                'create_form': manager.get_create_form(self.object),
                'page_obj': page_obj,
            }

        context['related_data'] = related_data
        return context

class CustomCreateViewMixin(CustomPermissionMixin, SubscriptionMixin, CreateView):
    permission_action = 'add'


class CustomUpdateViewMixin(CustomPermissionMixin, SubscriptionMixin, UpdateView):
    permission_action = 'change'
    redirect_url = None


class CustomDeleteViewMixin(CustomPermissionMixin, SubscriptionMixin, View):
    permission_action = 'delete'
    model = None
    redirect_url = None
    redirect_kwargs = {}

    def get(self, request, *args, **kwargs):
        obj = get_object_or_404(self.model, pk=kwargs['pk'])
        obj.delete()
        messages.success(request, f"{self.model._meta.verbose_name} deleted successfully.")
        redirect_kwargs = {k: v for k, v in kwargs.items() if k != 'pk'}
        return redirect(reverse(self.redirect_url, kwargs=redirect_kwargs) if redirect_kwargs else self.redirect_url)
