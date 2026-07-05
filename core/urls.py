from django.contrib import admin
from django.urls import path, include, re_path
from django.views.static import serve

from core.settings import ENVIRONMENT, MEDIA_ROOT, STATIC_ROOT
from src.core.handlers import (
    handler404, handler500
)

urlpatterns = []

""" HANDLERS ------------------------------------------------------------------------------------------------------- """
handler404 = handler404
handler500 = handler500

""" INTERNAL REQUIRED APPS ----------------------------------------------------------------------------------------- """
urlpatterns += [
    path('', include('src.services.analytics.urls', namespace='analytics')),
    path('', include('src.services.doctor.urls', namespace='doctor')),
    path('', include('src.services.ehr.urls', namespace='ehr')),
    path('', include('src.services.consultations.urls', namespace='consultations')),
    path('', include('src.services.billing.urls', namespace='billing')),
    path('', include('src.services.telepharmacy.urls', namespace='telepharmacy')),
    path('', include('src.services.organization.urls', namespace='organization')),
    path('', include('src.services.appointment.urls', namespace='appointment')),

    path('', include('src.services.finance.urls', namespace='finance')),

    path('', include('src.services.users.urls', namespace='users')),
]

""" EXTERNAL REQUIRED APPS ----------------------------------------------------------------------------------------- """
urlpatterns += [
    path('admin/', admin.site.urls),
    path('accounts/', include('allauth.urls')),
    path("chaining/", include("smart_selects.urls")),

    path('', include('src.apps.stripe.urls', namespace='stripe')),
    path('', include('src.apps.chatbot.urls', namespace='chatbot')),

    path('', include('src.website.urls', namespace='website')),

]

""" STATIC AND MEDIA FILES ----------------------------------------------------------------------------------------- """
urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': MEDIA_ROOT}),
    re_path(r'^static/(?P<path>.*)$', serve, {'document_root': STATIC_ROOT}),
]

""" DEVELOPMENT ONLY -------------------------------------------------------------------------------------------- """
