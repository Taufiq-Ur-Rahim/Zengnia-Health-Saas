from django.shortcuts import render, get_object_or_404
from src.core.mixins import AjaxCRUDView
from src.services.ehr.filters import MedicalCodeFilter, EncounterFilter, VitalSignFilter, \
    PrescriptionFilter, MedicalRecordFilter, MedicalRecordDocumentFilter, ProgressNoteFilter, CarePlanFilter, \
    SpecialtyFilter, RecordTypeFilter, DiagnosisTestFilter, DiagnosisFilter
from src.services.ehr.forms import MedicalCodeForm, EncounterForm, VitalSignForm, PrescriptionForm, \
    SpecialtyForm, RecordTypeForm, MedicalRecordForm, MedicalRecordDocumentForm, ProgressNoteForm, CarePlanForm, \
    DiagnosisForm, DiagnosisTestForm
from src.services.ehr.mixins import GenericListViewMixin, GenericDeleteViewMixin, GenericDetailViewMixin
from src.services.ehr.models import MedicalCode, Encounter, VitalSign, Prescription, Specialty, RecordType, \
    MedicalRecord, MedicalRecordDocument, ProgressNote, CarePlan, Diagnosis, DiagnosisTest


# Create your views here.

class MedicalCodeListView(GenericListViewMixin):
    model = MedicalCode
    filter_class = MedicalCodeFilter
    form_class = MedicalCodeForm


class MedicalCodeCreateView(AjaxCRUDView):
    model = MedicalCode
    form_class = MedicalCodeForm


class MedicalCodeUpdateView(AjaxCRUDView):
    model = MedicalCode
    form_class = MedicalCodeForm


class MedicalCodeDeleteView(GenericDeleteViewMixin):
    model = MedicalCode
    redirect_url = "ehr:medicalcode_list"


class EncounterListView(GenericListViewMixin):
    model = Encounter
    filter_class = EncounterFilter
    form_class = EncounterForm
    patient_lookup = 'patient'
    doctor_lookup = 'appointment__doctor__user'
    owner_lookup = 'appointment__doctor__organization__owned_by'


class EncounterCreateView(AjaxCRUDView):
    model = Encounter
    form_class = EncounterForm


class EncounterDetailView(GenericDetailViewMixin):
    model = Encounter
    patient_lookup = 'patient'
    doctor_lookup = 'appointment__doctor__user'
    owner_lookup = 'appointment__doctor__organization__owned_by'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        encounter = self.object

        # Related models for detail page
        context["vitals"] = VitalSign.objects.filter(encounter=encounter)
        context["prescriptions"] = Prescription.objects.filter(encounter=encounter)
        context["diagnoses"] = Diagnosis.objects.filter(encounter=encounter).select_related("diagnosis_test",
                                                                                            "diagnosis_code")
        context["diagnosis_tests"] = DiagnosisTest.objects.filter(encounter=encounter)
        context["progress_notes"] = ProgressNote.objects.filter(encounter=encounter)
        context["care_plans"] = CarePlan.objects.filter(encounter=encounter)
        context["medical_records"] = MedicalRecord.objects.filter(patient=encounter.patient)

        return context


class EncounterUpdateView(AjaxCRUDView):
    model = Encounter
    form_class = EncounterForm


class EncounterDeleteView(GenericDeleteViewMixin):
    model = Encounter
    redirect_url = "ehr:encounter_list"


class DiagnosisTestListView(GenericListViewMixin):
    model = DiagnosisTest
    filter_class = DiagnosisTestFilter
    form_class = DiagnosisTestForm
    patient_lookup = 'encounter__patient'
    doctor_lookup = 'doctor__user'
    owner_lookup = 'doctor__user__organization__members__user'


class DiagnosisTestCreateView(AjaxCRUDView):
    model = DiagnosisTest
    filter_class = DiagnosisTestFilter
    form_class = DiagnosisTestForm


class DiagnosisTestUpdateView(AjaxCRUDView):
    model = DiagnosisTest
    filter_class = DiagnosisTestFilter
    form_class = DiagnosisTestForm


class DiagnosisTestDeleteView(GenericDeleteViewMixin):
    model = DiagnosisTest
    redirect_url = "ehr:diagnosistest_list"


class DiagnosisListView(GenericListViewMixin):
    model = Diagnosis
    filter_class = DiagnosisFilter
    form_class = DiagnosisForm
    patient_lookup = 'encounter__patient'
    doctor_lookup = 'doctor__user'
    owner_lookup = 'doctor__user__organization__members__user'


class DiagnosisCreateView(AjaxCRUDView):
    model = Diagnosis
    filter_class = DiagnosisFilter
    form_class = DiagnosisForm


class DiagnosisUpdateView(AjaxCRUDView):
    model = Diagnosis
    filter_class = DiagnosisFilter
    form_class = DiagnosisForm


class DiagnosisDeleteView(GenericDeleteViewMixin):
    model = Diagnosis
    redirect_url = "ehr:diagnosis_list"


class VitalSignListView(GenericListViewMixin):
    model = VitalSign
    filter_class = VitalSignFilter  # Optional
    form_class = VitalSignForm
    patient_lookup = 'encounter__patient'
    doctor_lookup = 'encounter__doctor__user'
    owner_lookup = 'encounter__doctor__user__organization__members__user'


class VitalSignCreateView(AjaxCRUDView):
    model = VitalSign
    form_class = VitalSignForm


class VitalSignUpdateView(AjaxCRUDView):
    model = VitalSign
    form_class = VitalSignForm


class VitalSignDeleteView(GenericDeleteViewMixin):
    model = VitalSign
    redirect_url = "ehr:vitalsign_list"


class PrescriptionListView(GenericListViewMixin):
    model = Prescription
    filter_class = PrescriptionFilter
    form_class = PrescriptionForm
    patient_lookup = 'encounter__patient'
    doctor_lookup = 'doctor__user'
    owner_lookup = 'doctor__user__organization__members__user'


class PrescriptionCreateView(AjaxCRUDView):
    model = Prescription
    form_class = PrescriptionForm

    def post_additional_data(self, instance):
        instance.doctor = self.request.user.doctor_profile


class PrescriptionUpdateView(AjaxCRUDView):
    model = Prescription
    form_class = PrescriptionForm


class PrescriptionDeleteView(GenericDeleteViewMixin):
    model = Prescription
    redirect_url = "prescription:prescription_list"


class SpecialtyListView(GenericListViewMixin):
    model = Specialty
    filter_class = SpecialtyFilter
    form_class = SpecialtyForm


class SpecialtyCreateView(AjaxCRUDView):
    model = Specialty
    form_class = SpecialtyForm


class SpecialtyUpdateView(AjaxCRUDView):
    model = Specialty
    form_class = SpecialtyForm


class SpecialtyDeleteView(GenericDeleteViewMixin):
    model = Specialty
    redirect_url = "ehr:specialty_list"


class RecordTypeListView(GenericListViewMixin):
    model = RecordType
    filter_class = RecordTypeFilter
    form_class = RecordTypeForm


class RecordTypeCreateView(AjaxCRUDView):
    model = RecordType
    form_class = RecordTypeForm


class RecordTypeUpdateView(AjaxCRUDView):
    model = RecordType
    form_class = RecordTypeForm


class RecordTypeDeleteView(GenericDeleteViewMixin):
    model = RecordType
    redirect_url = "ehr:recordtype_list"


class MedicalRecordListView(GenericListViewMixin):
    model = MedicalRecord
    filter_class = MedicalRecordFilter
    form_class = MedicalRecordForm


class MedicalRecordCreateView(AjaxCRUDView):
    model = MedicalRecord
    form_class = MedicalRecordForm
    patient_lookup = 'patient'

    def post_additional_data(self, instance):
        instance.patient = self.request.user


class MedicalRecordUpdateView(AjaxCRUDView):
    model = MedicalRecord
    form_class = MedicalRecordForm

    def post_additional_data(self, instance):
        instance.patient = self.request.user


class MedicalRecordDeleteView(GenericDeleteViewMixin):
    model = MedicalRecord
    redirect_url = "ehr:medicalrecord_list"


class MedicalRecordDocumentListView(GenericListViewMixin):
    model = MedicalRecordDocument
    filter_class = MedicalRecordDocumentFilter
    form_class = MedicalRecordDocumentForm
    patient_lookup = 'record__patient'


class MedicalRecordDocumentCreateView(AjaxCRUDView):
    model = MedicalRecordDocument
    form_class = MedicalRecordDocumentForm
    filter_class = MedicalRecordDocumentFilter


class MedicalRecordDocumentUpdateView(AjaxCRUDView):
    model = MedicalRecordDocument
    form_class = MedicalRecordDocumentForm


class MedicalRecordDocumentDeleteView(GenericDeleteViewMixin):
    model = MedicalRecordDocument
    redirect_url = "ehr:medicalrecorddocument_list"


class ProgressNoteListView(GenericListViewMixin):
    model = ProgressNote
    filter_class = ProgressNoteFilter
    form_class = ProgressNoteForm
    patient_lookup = 'patient'
    doctor_lookup = 'encounter__doctor__user'
    owner_lookup = 'encounter__doctor__user__organization__members__user'


class ProgressNoteCreateView(AjaxCRUDView):
    model = ProgressNote
    form_class = ProgressNoteForm


class ProgressNoteUpdateView(AjaxCRUDView):
    model = ProgressNote
    form_class = ProgressNoteForm


class ProgressNoteDeleteView(GenericDeleteViewMixin):
    model = ProgressNote
    redirect_url = "ehr:progressnote_list"


class CarePlanListView(GenericListViewMixin):
    model = CarePlan
    filter_class = CarePlanFilter
    form_class = CarePlanForm
    patient_lookup = 'patient'
    doctor_lookup = 'encounter__doctor__user'
    owner_lookup = 'encounter__doctor__user__organization__members__user'


class CarePlanCreateView(AjaxCRUDView):
    model = CarePlan
    form_class = CarePlanForm


class CarePlanUpdateView(AjaxCRUDView):
    model = CarePlan
    form_class = CarePlanForm


class CarePlanDeleteView(GenericDeleteViewMixin):
    model = CarePlan
    redirect_url = "ehr:careplan_list"
