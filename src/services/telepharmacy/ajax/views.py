from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from src.services.ehr.models import Prescription
from src.services.telepharmacy.models import PrescriptionRequest, PrescriptionRequestItem


@method_decorator(csrf_exempt, name='dispatch')
class AddPrescriptionItemsView(View):
    def post(self, request, pk):
        prescription_request = get_object_or_404(PrescriptionRequest, pk=pk)
        prescription_ids = request.POST.getlist('prescription_ids')
        prescription_ids_str = request.POST.get('prescription_ids')
        if prescription_ids_str and not prescription_ids:
            prescription_ids = prescription_ids_str.split(',')
        prescription_ids_alt = []
        for key, value in request.POST.items():
            if key == 'prescription_ids':
                prescription_ids_alt.append(value)
            elif key.startswith('prescription_ids['):
                prescription_ids_alt.append(value)
        try:
            import json
            body_data = json.loads(request.body)
            prescription_ids_json = body_data.get('prescription_ids', [])
            if prescription_ids_json and not prescription_ids:
                prescription_ids = prescription_ids_json
        except:
            pass
        try:
            added_items = []
            for prescription_id in prescription_ids:
                prescription = get_object_or_404(Prescription, pk=prescription_id)
                if not PrescriptionRequestItem.objects.filter(
                        request=prescription_request,
                        prescription=prescription
                ).exists():
                    item = PrescriptionRequestItem.objects.create(
                        request=prescription_request,
                        prescription=prescription,
                        priority=prescription_request.priority
                    )
                    added_items.append({
                        'id': item.id,
                        'prescription': str(item.prescription),
                        'status': item.get_status_display()
                    })

            return JsonResponse({
                'success': True,
                'message': f'Added {len(added_items)} items successfully',
                'added_items': added_items
            })

        except Exception as e:
            import traceback
            print("Error:", traceback.format_exc())
            return JsonResponse({
                'success': False,
                'message': f'Error adding items: {str(e)}'
            }, status=400)
