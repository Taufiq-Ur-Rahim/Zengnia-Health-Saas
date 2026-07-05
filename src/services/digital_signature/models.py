from django.db import models
from django.conf import settings
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography.exceptions import InvalidSignature
import base64
import json
from django.utils import timezone


class DigitalSignatureProfile(models.Model):
    """
    Stores digital certificate and key information for licensed prescribers
    """
    prescriber = models.OneToOneField(
        'doctor.Doctor',
        on_delete=models.CASCADE,
        related_name='signature_profile'
    )

    # RSA Key Pair (encrypted storage)
    private_key = models.BinaryField(editable=False, null=True, blank=True)
    public_key = models.TextField(editable=False)

    # Certificate information
    certificate_serial = models.CharField(max_length=100, unique=True, blank=True)
    certificate_authority = models.CharField(max_length=200, default="TeleMed CA")
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()

    # Status
    is_active = models.BooleanField(default=True)
    revocation_reason = models.TextField(blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)

    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Digital Signature Profile"
        verbose_name_plural = "Digital Signature Profiles"

    def generate_key_pair(self):
        """Generate RSA key pair for the prescriber"""
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )

        # Store private key (encrypted)
        private_pem = private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.BestAvailableEncryption(
                settings.SECRET_KEY.encode()
            )
        )

        # Store public key
        public_key = private_key.public_key()
        public_pem = public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo
        )

        self.private_key = private_pem
        self.public_key = public_pem.decode()
        self.valid_from = timezone.now()
        self.valid_until = timezone.now() + timezone.timedelta(days=365)  # 1 year validity

    def sign_data(self, data):
        """Sign data with private key"""
        if not self.private_key or not self.is_active:
            raise ValueError("Signature profile not active or keys not generated")

        # Load private key
        private_key = serialization.load_pem_private_key(
            self.private_key,
            password=settings.SECRET_KEY.encode(),
        )

        # Convert data to bytes if it's a string
        if isinstance(data, str):
            data = data.encode('utf-8')

        # Create signature
        signature = private_key.sign(
            data,
            padding.PSS(
                mgf=padding.MGF1(hashes.SHA256()),
                salt_length=padding.PSS.MAX_LENGTH
            ),
            hashes.SHA256()
        )

        return base64.b64encode(signature).decode()

    def verify_signature(self, data, signature):
        """Verify signature with public key"""
        public_key = serialization.load_pem_public_key(
            self.public_key.encode()
        )

        signature_bytes = base64.b64decode(signature)

        if isinstance(data, str):
            data = data.encode('utf-8')

        try:
            public_key.verify(
                signature_bytes,
                data,
                padding.PSS(
                    mgf=padding.MGF1(hashes.SHA256()),
                    salt_length=padding.PSS.MAX_LENGTH
                ),
                hashes.SHA256()
            )
            return True
        except InvalidSignature:
            return False


class SignatureAuditLog(models.Model):
    """
    Audit trail for all digital signature activities
    """
    ACTION_CHOICES = (
        ('sign', 'Document Signed'),
        ('verify', 'Signature Verified'),
        ('revoke', 'Certificate Revoked'),
        ('renew', 'Certificate Renewed'),
    )

    signature_profile = models.ForeignKey(DigitalSignatureProfile, on_delete=models.CASCADE)
    action = models.CharField(max_length=10, choices=ACTION_CHOICES)
    document_type = models.CharField(max_length=100)  # e.g., 'prescription', 'diagnosis'
    document_id = models.PositiveIntegerField()
    ip_address = models.GenericIPAddressField()
    user_agent = models.TextField(blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    details = models.JSONField(default=dict)

    class Meta:
        verbose_name = "Signature Audit Log"
        verbose_name_plural = "Signature Audit Logs"
        ordering = ['-timestamp']
