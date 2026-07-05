from django.urls import path

from .views import (
    InsuranceProviderListView,
    PatientInsuranceListView, PatientInsuranceCreateView, PatientInsuranceUpdateView, PatientInsuranceDeleteView,
    InvoiceListView, InvoiceCreateView, InvoiceUpdateView, InvoiceDeleteView,
    InsuranceClaimListView, InsuranceClaimCreateView, InsuranceClaimDeleteView,
    PaymentListView, PaymentCreateView, PaymentUpdateView, PaymentDeleteView,
    RefundListView, RefundCreateView, RefundUpdateView, RefundDeleteView, InsuranceProviderDetailView,
    ClaimRequestListView, ClaimRequestActionView, ClaimRequestDeleteView, ClaimRequestCreateView,
    InsuranceClaimActionView
)

app_name = "billing"

urlpatterns = [
    path("insurance-providers/", InsuranceProviderListView.as_view(), name="insuranceprovider_list"),
    path("insurance-providers/<str:pk>/detail/", InsuranceProviderDetailView.as_view(),
         name="insuranceprovider_detail"),
]

urlpatterns += [
    # Patient Insurance
    path("patient-insurance/", PatientInsuranceListView.as_view(), name="patientinsurance_list"),
    path("patient-insurance/create/", PatientInsuranceCreateView.as_view(), name="patientinsurance_create"),
    path("patient-insurance/<str:pk>/update/", PatientInsuranceUpdateView.as_view(), name="patientinsurance_update"),
    path("patient-insurance/<str:pk>/delete/", PatientInsuranceDeleteView.as_view(), name="patientinsurance_delete"),
]

urlpatterns += [
    # Patient Insurance
    path("claim-request/", ClaimRequestListView.as_view(), name="claimrequest_list"),
    path("claim-request/create/", ClaimRequestCreateView.as_view(), name="claimrequest_create"),
    path("claim-request/<str:pk>/action/", ClaimRequestActionView.as_view(), name="claimrequest_action"),
    path("claim-request/<str:pk>/delete/", ClaimRequestDeleteView.as_view(), name="claimrequest_delete"),
]
urlpatterns += [
    # Claims
    path("insurance-claims/", InsuranceClaimListView.as_view(), name="insuranceclaim_list"),
    path("insurance-claims/create/", InsuranceClaimCreateView.as_view(), name="insuranceclaim_create"),

    path('insurance-claims/<str:pk>/detail/', InsuranceClaimActionView.as_view(), name='insuranceclaim_detail'),

    path("insurance-claims/<str:pk>/delete/", InsuranceClaimDeleteView.as_view(), name="insuranceclaim_delete"),
]
urlpatterns += [
    # Invoices
    path("invoices/", InvoiceListView.as_view(), name="invoice_list"),
    path("invoices/create/", InvoiceCreateView.as_view(), name="invoice_create"),
    path("invoices/<str:pk>/update/", InvoiceUpdateView.as_view(), name="invoice_update"),
    path("invoices/<str:pk>/delete/", InvoiceDeleteView.as_view(), name="invoice_delete"),
]

urlpatterns += [
    # Payments
    path("payments/", PaymentListView.as_view(), name="payment_list"),
    path("payments/create/", PaymentCreateView.as_view(), name="payment_create"),
    path("payments/<str:pk>/update/", PaymentUpdateView.as_view(), name="payment_update"),
    path("payments/<str:pk>/delete/", PaymentDeleteView.as_view(), name="payment_delete"),
]
urlpatterns += [
    # Refunds
    path("refunds/", RefundListView.as_view(), name="refund_list"),
    path("refunds/create/", RefundCreateView.as_view(), name="refund_create"),
    path("refunds/<str:pk>/update/", RefundUpdateView.as_view(), name="refund_update"),
    path("refunds/<str:pk>/delete/", RefundDeleteView.as_view(), name="refund_delete"),
]
