from django.urls import path
from django.views.generic import TemplateView

from src.services.users.views import CrossAuthView, UserUpdateView, UserDeleteView, \
    UserDetailView, \
    UserPasswordResetView, OrganizationSignupWizardView, OrganizationUpdateView, PharmacyUpdateView, \
    UserAccountUpdateView, \
    UserPasswordChangeView, BillerListView, BillerCreateView, PatientMedicalHistoryView, PatientSignupWizardView

app_name = 'users'

urlpatterns = [
    path('cross-auth/', CrossAuthView.as_view(), name='cross-auth'),
    path('select-role/', TemplateView.as_view(template_name='users/role.html'), name='role'),
    path('register-organization/', OrganizationSignupWizardView.as_view(), name='organization-signup'),
    path('register-patient/', PatientSignupWizardView.as_view(), name='patient-signup'),

]

urlpatterns += [
    # Insurance Providers
    path("biller-list/", BillerListView.as_view(), name="user_list"),
    path("biller-create/", BillerCreateView.as_view(), name="user_create"),

]
urlpatterns += [
    # path('user/', UserListView.as_view(), name='user_list'),
    # path('user/create/', UserCreateView.as_view(), name='user_create'),
    path('user/detail/<int:pk>/', UserDetailView.as_view(), name='user_detail'),
    path('patient/<int:pk>/detail/', PatientMedicalHistoryView.as_view(), name='patient_detail'),

    path('user/<str:pk>/password/reset/', UserPasswordResetView.as_view(), name='user-password-reset-view'),
    path('user/update/<int:pk>/', UserUpdateView.as_view(), name='user_update'),
    path('user/delete/<int:pk>/', UserDeleteView.as_view(), name='user_delete'),

]
urlpatterns += [
    path('organization-update/', OrganizationUpdateView.as_view(), name='organization_update'),
    path('pharmacy-update/', PharmacyUpdateView.as_view(), name='pharmacy_update'),
    path('user-account-update/', UserAccountUpdateView.as_view(), name='account_update'),
    path('password-change/', UserPasswordChangeView.as_view(), name='password_change'),

]
