from datetime import datetime, timedelta
from django.db import models
from django import template
from django.urls import reverse
import re

from src.apps.stripe.models import Subscription
from src.core.bll import get_action_urls

register = template.Library()


@register.simple_tag
def relative_url(value, field_name, urlencode=None):
    url = '?{}={}'.format(field_name, value)
    if urlencode:
        querystring = urlencode.split('&')
        filtered_querystring = filter(lambda p: p.split('=')[0] != field_name, querystring)
        encoded_querystring = '&'.join(filtered_querystring)
        url = '{}&{}'.format(url, encoded_querystring)
    return url


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


@register.inclusion_tag('include/model_form_create.html')
def model_form_create(action_url, form, obj):
    action_url = reverse(action_url)
    return {
        'form': form,
        'action_url': action_url,
        'obj': obj
    }


@register.inclusion_tag('include/model_form_create.html')
def model_form_create_detail(action_url, form, obj):
    """
    Same as `model_form_create`, but expects `action_url` to be a full URL, not a view name.
    """
    return {
        'form': form,
        'action_url': action_url,  # already a resolved URL
        'obj': obj
    }


@register.inclusion_tag('include/model_form_delete.html')
def model_form_detail_delete(action_url, instance, instance_id):
    return {
        'instance': instance,
        'action_url': action_url,
        'instance_id': instance_id,
    }


@register.inclusion_tag('include/model_form_update.html')
def model_form_update(action_url, instance, form):
    action_url = reverse(action_url, kwargs={'pk': instance.pk})
    return {
        'form': form,
        'action_url': action_url,
        'instance_id': instance.pk,
        'instance_model_name': instance._meta.model_name,
    }


@register.inclusion_tag('include/model_form_detail.html')
def model_form_detail(action_url, instance):
    action_url = reverse(action_url, kwargs={'pk': instance.pk})
    return {
        'action_url': action_url,
        'instance_id': instance.pk,
        'instance_model_name': instance._meta.model_name,
        'instance': instance,
    }


@register.inclusion_tag('include/model_form_delete.html')
def model_form_delete(action_url, instance, instance_id):
    action_url = reverse(action_url, kwargs={'pk': instance_id})
    return {
        'instance': instance,
        'action_url': action_url,
        'instance_id': instance_id,
    }


@register.filter
def get_item(dictionary, key):
    return dictionary.get(key)


def get_display_fields(self, user=None):
    """Return fields based on the user role."""
    fields = ['item_category', 'item', 'issue_by', 'issued_to']
    if user and user.is_staff:
        fields.append('is_active')  # Add is_active field for staff users
    return fields


@register.filter
def get_field_value(obj, field_name):
    """
    Given an object and field name, return the value of that field.
    If it's a related field, try to fetch its string representation.
    If it's a DateTimeField, format it to only show the date.
    """
    try:
        field_value = getattr(obj, field_name)

        # If it's a DateTimeField, format it to show only the date
        if isinstance(field_value, datetime):
            return field_value.date()  # Returns only the date part

        # If the field is a ForeignKey or a related field, try to return its string representation
        if field_value is not None and hasattr(field_value, '__str__'):
            return str(field_value)

        return field_value
    except AttributeError:
        return None


@register.filter
def format_field_name(value):
    """Format field names to be capitalized and space-separated."""
    # Convert snake_case to space-separated words and capitalize first letter
    value = re.sub(r'(_|\b)([a-zA-Z])', lambda m: ' ' + m.group(2).upper(), value).strip()
    return value


@register.filter
def action_urls_for(obj, user):
    return obj.get_action_urls(user)


@register.filter
def create_action_url_for(model_class, user):
    return model_class.get_action_urls(user).get("create", None)


@register.filter
def get_verbose_name(model_class):
    return model_class._meta.verbose_name.title()


@register.filter
def get_list_url(model_class, user):
    """
    Reversed: True
    Returns the list URL for the given model class based on its action URLs.
    """
    action_urls = model_class.get_action_urls(user)
    return reverse(action_urls.get("list")) if action_urls.get('list') else '#'


@register.filter
def get_create_url(model_class, user):
    """
    Reversed: False
    Returns the creation URL for the given model class based on its action URLs.
    """
    action_urls = model_class.get_action_urls(user)
    return action_urls.get("create", '#')


@register.filter
def get_model_name(model_class):
    """
    Get Model Name From Model Class
    """
    return model_class._meta.model_name


@register.filter
def get_field_display_value(instance, field_name):
    display_method = f'get_{field_name}_display'
    if hasattr(instance, display_method):
        return getattr(instance, display_method)()
    value = getattr(instance, field_name, '-')
    return value if value is not None else ''


@register.filter
def get_long_text_fields(instance):
    """
    Returns a list of field names that are TextFields on the instance's model.
    """
    if not instance:
        return []

    model = instance.__class__
    long_fields = [
        field.name
        for field in model._meta.get_fields()
        if isinstance(field, models.TextField)
    ]
    return long_fields


@register.filter
def get_field_type(instance, field_name):
    try:
        return instance._meta.get_field(field_name).get_internal_type()
    except Exception:
        return ''


@register.filter
def image_or_placeholder(image, placeholder=None):
    if image:
        return image.url

    if placeholder:
        return f"https://placehold.co/{placeholder}"
    return "https://placehold.co/100"


@register.filter
def multiply(value, arg):
    return value * arg


@register.filter
def add_days(date, days):
    return date + timedelta(days=days)


@register.filter
def get_badge(value):
    if value in ['pending', 'applied', 'Pending', 'processing']:
        return f'<span class="badge rounded-pill bg-warning text-dark">{value}</span>'
    elif value in ['completed', 'success', 'approved', 'paid', 'card', 'active', 'Completed', 'resolved', 'items']:
        return f'<span class="badge rounded-pill bg-success text-white">{value}</span>'
    elif value in ['online', 'cancel', 'cancelled', 'unpaid', 'failed', 'banned', 'rejected', 'order']:
        return f'<span class="badge rounded-pill bg-danger text-white">{value}</span>'
    else:
        return f'<span class="badge rounded-pill bg-secondary text-dark">{value}</span>'


@register.filter
def filter_by_status(subscriptions, status):
    """Filter subscriptions by status"""
    return [sub for sub in subscriptions if sub.status == status]


@register.filter
def has_active_subscription(user, price_id):
    """Check if user has an active subscription for a given price"""
    try:
        # Get user's stripe customer
        stripe_customer = user.stripe_customer
        if not stripe_customer:
            return False

        return Subscription.objects.filter(
            customer=stripe_customer,
            price_id=price_id,
            status__in=['active', 'trialing', 'past_due', 'unpaid', 'paused']
        ).exists()
    except:
        return False


@register.filter
def get_day_name(day_number):
    days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
    return days[day_number] if 0 <= day_number < 7 else 'Unknown'


@register.filter
def get_claim_status_badge(status):
    status_map = {
        'draft': 'secondary',
        'submitted': 'info',
        'received': 'primary',
        'processing': 'warning',
        'additional_info': 'warning',
        'paid': 'success',
        'denied': 'danger',
        'appealed': 'warning',
        'closed': 'dark',
    }
    return status_map.get(status, 'secondary')


@register.filter
def get_claim_progress(status):
    progress_map = {
        'draft': 20,
        'submitted': 40,
        'received': 60,
        'processing': 70,
        'additional_info': 70,
        'paid': 90,
        'denied': 90,
        'appealed': 80,
        'closed': 100,
    }
    return progress_map.get(status, 0)


@register.filter
def get_history_badge(action):
    badge_map = {
        'created': 'secondary',
        'submitted': 'info',
        'received': 'primary',
        'processing': 'warning',
        'additional_info': 'warning',
        'paid': 'success',
        'denied': 'danger',
        'appealed': 'warning',
        'closed': 'dark',
        'updated': 'info',
    }
    return badge_map.get(action, 'secondary')
