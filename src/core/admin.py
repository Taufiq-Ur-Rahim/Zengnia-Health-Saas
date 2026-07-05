from django.contrib import admin

from .models import (
    Country, Application, DemoRequest
)


@admin.register(Application)
class ApplicationAdmin(admin.ModelAdmin):
    list_display = ('name', 'short_name', 'tagline', 'is_active', 'created_on')


@admin.register(Country)
class CountryAdmin(admin.ModelAdmin):
    list_display = ('name', 'short_name', 'language', 'phone_code', 'is_active', 'created_on')


@admin.register(DemoRequest)
class CountryAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'product')
