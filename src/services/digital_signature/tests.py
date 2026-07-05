# # apps/digital_signature/views.py
# from rest_framework.decorators import api_view, permission_classes
# from rest_framework.response import Response
# from rest_framework import status
# from .models import DigitalSignatureProfile
# from ehr.models import Prescription
#
# @api_view(['POST'])
# @permission_classes([IsAuthenticated])
# def sign_prescription(request, prescription_id):
#     """API endpoint to digitally sign a prescription"""
#     try:
#         prescription = Prescription.objects.get(id=prescription_id, doctor=request.user.doctor_profile)
#         prescription.sign_prescription(request)
#         return Response({'status': 'signed', 'prescription_id': prescription.id})
#     except Prescription.DoesNotExist:
#         return Response({'error': 'Prescription not found'}, status=status.HTTP_404_NOT_FOUND)
#     except Exception as e:
#         return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
#
# @api_view(['GET'])
# @permission_classes([IsAuthenticated])
# def verify_prescription_signature(request, prescription_id):
#     """API endpoint to verify prescription signature"""
#     try:
#         prescription = Prescription.objects.get(id=prescription_id)
#         is_valid = prescription.verify_signature()
#         return Response({
#             'is_valid': is_valid,
#             'validation_errors': prescription.validation_errors
#         })
#     except Prescription.DoesNotExist:
#         return Response({'error': 'Prescription not found'}, status=status.HTTP_404_NOT_FOUND)