from django.urls import path
from django.views.generic import TemplateView

from .ajax.views import AddPrescriptionItemsView
from .views import (DrugCategoryListView, DrugCategoryCreateView, DrugCategoryUpdateView, DrugCategoryDeleteView,
                    DrugInventoryListView, DrugInventoryCreateView, DrugInventoryUpdateView, DrugInventoryDeleteView,
                    PrescriptionRequestListView, PrescriptionOrderListView,
                    PrescriptionRefillRequestListView, BillingTransactionListView, PrescriptionShipmentListView,
                    PrescriptionRequestCreateView, PrescriptionRequestUpdateView, PrescriptionRequestDetailView,
                    PrescriptionRequestItemDeleteView, PrescriptionRequestSubmitView, PrescriptionRequestDeleteView,
                    PrescriptionOrderDetailView, ProcessPrescriptionRequestView, CreateOrderFromRequestView,
                    RejectPrescriptionRequestView, PharmacyPrescriptionRequestListView,
                    PrescriptionShipmentUpdateView, PharmacySetupView, PharmacistManageView, PharmacistDetailView,
                    PharmacyListView, PharmacistAvailabilityView, ConsultationCreateView, get_available_slots,
                    CreatePaymentView, PaymentSuccessView, PaymentCancelView, PharmacyPrescriptionRequestDetailView,
                    PrescriptionOrderCreatePaymentView, PrescriptionOrderPaymentSuccessView,
                    PrescriptionOrderPaymentCancelView, EncounterPrescriptionRequestCreateView, )

app_name = 'telepharmacy'
urlpatterns = [
    path('pharmacy-select/<str:encounter_id>/', EncounterPrescriptionRequestCreateView.as_view(), name='pharmacies'),
    path('pharmacy/setup/', PharmacySetupView.as_view(), name='pharmacy_setup'),
    path('pharmacist/', PharmacyListView.as_view(), name='pharmacist_list'),
    path('pharmacist/add/', PharmacistManageView.as_view(), name='pharmacist_create'),
    path('pharmacist/<str:pk>/edit/', PharmacistManageView.as_view(), name='pharmacist_update'),
    path('pharmacist/<str:pk>/', PharmacistDetailView.as_view(), name='pharmacist_detail'),
]
urlpatterns += [

    path("drug-category/", DrugCategoryListView.as_view(), name="drugcategory_list"),
    path("drug-category/create/", DrugCategoryCreateView.as_view(), name="drugcategory_create"),
    path("drug-category/<str:pk>/update/", DrugCategoryUpdateView.as_view(), name="drugcategory_update"),
    path("drug-category/<str:pk>/delete/", DrugCategoryDeleteView.as_view(), name="drugcategory_delete"),
]

urlpatterns += [

    path("drug-inventory/", DrugInventoryListView.as_view(), name="druginventory_list"),
    path("drug-inventory/create/", DrugInventoryCreateView.as_view(), name="druginventory_create"),
    path("drug-inventory/<str:pk>/update/", DrugInventoryUpdateView.as_view(), name="druginventory_update"),
    path("drug-inventory/<str:pk>/delete/", DrugInventoryDeleteView.as_view(), name="druginventory_delete"),
]

urlpatterns += [
    path("prescription-request/", PrescriptionRequestListView.as_view(), name="prescriptionrequest_list"),
    path("prescription-request/create/", PrescriptionRequestCreateView.as_view(), name="prescriptionrequest_create"),
    path("prescription-request/<str:pk>/detail/", PrescriptionRequestDetailView.as_view(),
         name="prescriptionrequest_detail"),
    path("prescription-request/<str:pk>/submit/", PrescriptionRequestSubmitView.as_view(),
         name="prescriptionrequest_submit"),

    path("prescription-request/<str:pk>/delete/", PrescriptionRequestDeleteView.as_view(),
         name="prescriptionrequest_delete"),

    path('prescription-requests/<str:pk>/add-items/', AddPrescriptionItemsView.as_view(),
         name='prescriptionrequest-add-items'),

    path('prescription-items/<str:pk>/delete/', PrescriptionRequestItemDeleteView.as_view(),
         name='prescriptionrequestitem_delete'),
    path("prescription-request/<str:pk>/update/", PrescriptionRequestUpdateView.as_view(),
         name="prescriptionrequest_update"),

    path('pharmacy/prescription-requests/', PharmacyPrescriptionRequestListView.as_view(),
         name='pharmacyprescriptionrequest_list'),
    path('pharmacy/prescription-requests/<int:pk>/', PharmacyPrescriptionRequestDetailView.as_view(),
         name='pharmacyprescriptionrequest_detail'),

    path('prescription-requests/<int:pk>/', PrescriptionRequestDetailView.as_view(),
         name='prescriptionrequest_detail'),
    path('prescription-requests/<int:pk>/process/', ProcessPrescriptionRequestView.as_view(),
         name='prescriptionrequest_process'),
    path('prescription-requests/<int:pk>/create-order/', CreateOrderFromRequestView.as_view(),
         name='prescriptionrequest_create_order'),
    path('prescription-requests/<int:pk>/reject/', RejectPrescriptionRequestView.as_view(),
         name='prescriptionrequest_reject'),

]

urlpatterns += [

    path("prescription-order/", PrescriptionOrderListView.as_view(), name="prescriptionorder_list"),
    path('prescription-orders/<str:pk>/detail/', PrescriptionOrderDetailView.as_view(),
         name='prescriptionorder_detail'),
    path(
        "order/<int:order_id>/pharmacist/<int:pharmacist_id>/availability/",
        PharmacistAvailabilityView.as_view(),
        name="pharmacist-availability",
    ),
    path('api/available-slots/<int:pharmacist_id>/<int:order_id>/',
         get_available_slots,
         name='api_available_slots'),
    path('pharmacist-consultation/order/<int:order_id>/pharmacist/<int:pharmacist_id>/create-payment/',
         CreatePaymentView.as_view(),
         name='create_payment'),
    path('pharmacist-consultation/payment/success/', PaymentSuccessView.as_view(), name='payment_success'),
    path('pharmacist-consultation/payment/cancel/', PaymentCancelView.as_view(), name='payment_cancel'),
]

urlpatterns += [

    path("prescription-refill-request/", PrescriptionRefillRequestListView.as_view(),
         name="prescriptionrefillrequest_list"),
]

urlpatterns += [

    path("prescription-billing-transaction/", BillingTransactionListView.as_view(), name="billingtransaction_list"),
]

urlpatterns += [

    path("prescription-shipment/", PrescriptionShipmentListView.as_view(), name="prescriptionshipment_list"),
    path('prescription-shipment/<str:pk>/update/', PrescriptionShipmentUpdateView.as_view(), name="shipment_update")
]

urlpatterns += [

    path("prescription-order/<str:pk>/payment-create/", PrescriptionOrderCreatePaymentView.as_view(),
         name="prescriptionorderpayment_create"),
    path("prescription-order/payment-success/", PrescriptionOrderPaymentSuccessView.as_view(),
         name="prescriptionorderpayment_success"),
    path("prescription-order/payment-cancel/", PrescriptionOrderPaymentCancelView.as_view(),
         name="prescriptionorderpayment_cancel"),

]
