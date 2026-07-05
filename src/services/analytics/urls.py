from django.urls import path

from src.services.analytics.views import DashboardView, TelemedicineTemplateView, TelepharmaTemplateView, \
    MedicalBillingTemplateView, WalletTemplateView, PatientDashboardView

app_name = 'analytics'

# -------------------------
# ServiceCategory Views
# -------------------------
urlpatterns = [
    path('dashboard/', DashboardView.as_view(), name='dashboard'),
    path('patient/dashboard/', PatientDashboardView.as_view(), name='patient_dashboard'),
    path('telemedicine/', TelemedicineTemplateView.as_view(), name='telemedicine_list'),
    path('telepharmacy/', TelepharmaTemplateView.as_view(), name='telepharmacy_list'),
    path('billing/', MedicalBillingTemplateView.as_view(), name='billing_list'),
    path('wallet/', WalletTemplateView.as_view(), name='wallet_list'),

]
