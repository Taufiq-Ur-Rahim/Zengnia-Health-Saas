from src.apps.stripe.models import StripeCustomer, Subscription, Transfer, PaymentMethod, Payout
from src.services.appointment.models import Appointment, AppointmentTransaction, AppointmentServices, ConsentForm
from src.services.consultations.models import ZoomConfig, PharmacistConsultation, PharmacistConsultationNote, \
    AppointmentConsultation, AppointmentConsultationNote
from src.services.doctor.models import Doctor, DoctorAvailability, DoctorHoliday, DoctorBreak, \
    DoctorExperience, DoctorSpeciality, DoctorServices, DoctorAward, DoctorClinic, ClinicTiming
from src.services.ehr.models import MedicalCode, Encounter, VitalSign, Prescription, DiagnosisTest, \
    Diagnosis, Specialty, RecordType, MedicalRecord, MedicalRecordDocument, ProgressNote, CarePlan
from src.services.finance.models import Wallet, FinanceAccount, BankAccount, Withdrawal, Transaction, Charge
from src.services.organization.models import Organization
from src.services.billing.models import PatientInsurance, InsuranceClaim, InsurancePlan, InsuranceProvider, \
    InvoiceItem, Invoice, Payment, Refund, ClaimRequest
from src.services.telepharmacy.models import Pharmacy, PharmacyTiming, Pharmacist, PharmacistAvailability, \
    PharmacistTimeSlot, PharmacistBreak, PharmacistHoliday, DrugCategory, DrugInventory, PrescriptionRequest, \
    PrescriptionRequestItem, PrescriptionOrder, PrescriptionOrderItem, PrescriptionRefillRequest, RefillRequestItem, \
    RefillOrderLink, BillingTransaction, PrescriptionShipment
from src.services.users.models import User

MODEL_CLASS_LOOKUP = {
    'users': {
        'user': User
    },
    'appointment': {
        'appointment': Appointment,
        'appointmenttransaction': AppointmentTransaction,
        'appointmenservices': AppointmentServices,
        'consentform': ConsentForm,
    },
    'consultation': {
        'zoomconfig': ZoomConfig,
        'pharmacistconsultation': PharmacistConsultation,
        'pharmacistconsultationnote': PharmacistConsultationNote,
        'appointmentconsultation': AppointmentConsultation,
        'appointmentconsultationnote': AppointmentConsultationNote,
    },
    'organization': {
        'organization': Organization,
    },
    'doctor': {
        'doctor': Doctor,
        'doctoravailability': DoctorAvailability,
        'doctorholiday': DoctorHoliday,
        'doctorbreak': DoctorBreak,
        'doctorexperience': DoctorExperience,
        'doctorspeciality': DoctorSpeciality,
        'doctorservices': DoctorServices,
        'doctoraward': DoctorAward,
        'doctorclinic': DoctorClinic,
        'clinictiming': ClinicTiming
    },
    'ehr': {
        'medicalcode': MedicalCode,
        'encounter': Encounter,
        'vitalsign': VitalSign,
        'diagnosistest': DiagnosisTest,
        'diagnosis': Diagnosis,
        'specialty': Specialty,
        'recordtype': RecordType,
        'medicalrecord': MedicalRecord,
        'medicalrecorddocument': MedicalRecordDocument,
        'prescription': Prescription,
        'progressnote': ProgressNote,
        'careplan': CarePlan,
    },
    'telepharmacy': {
        'pharmacy': Pharmacy,
        'pharmacytiming': PharmacyTiming,
        'pharmacist': Pharmacist,
        'pharmacistavailability': PharmacistAvailability,
        'pharmacisttimeslot': PharmacistTimeSlot,
        'pharmacistbreak': PharmacistBreak,
        'pharmacistholiday': PharmacistHoliday,
        'drugcategory': DrugCategory,
        'druginventory': DrugInventory,
        'prescriptionrequest': PrescriptionRequest,
        'prescriptionrequestItem': PrescriptionRequestItem,
        'prescriptionorder': PrescriptionOrder,
        'prescriptionorderItem': PrescriptionOrderItem,
        'prescriptionrefillrequest': PrescriptionRefillRequest,
        'refillrequestitem': RefillRequestItem,
        'refillorderlink': RefillOrderLink,
        'billingtransaction': BillingTransaction,
        'prescriptionshipment': PrescriptionShipment,
    },
    'finance': {
        'wallet': Wallet,
        'withdrawal': Withdrawal,
        'transaction': Transaction,
        'charge': Charge,
        'financeaccount': FinanceAccount,
        'bankaccount': BankAccount,
    },
    'billing': {
        'insuranceprovider': InsuranceProvider,
        'patientinsurance': PatientInsurance,
        'insuranceclaim': InsuranceClaim,
        'insuranceplan': InsurancePlan,
        'claimrequest': ClaimRequest,
        'invoiceitem': InvoiceItem,
        'payment': Payment,
        'invoice': Invoice,
        'refund': Refund,
    },
    'stripe': {
        'subscription': Subscription,
        'paymentmethod': PaymentMethod,
        'refund': Refund,
        'transfer': Transfer,
        'payout': Payout,
        'stripecustomer': StripeCustomer,
    }
}
