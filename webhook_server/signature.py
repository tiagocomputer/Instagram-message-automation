import hashlib
import hmac


def verify_signature(app_secret: str, signature_header: str | None, raw_body: bytes) -> bool:
    """Valida a assinatura HMAC-SHA256 enviada pela Meta no header X-Hub-Signature-256.

    A Meta calcula HMAC-SHA256 do corpo cru da requisição usando o App Secret
    como chave, prefixa com 'sha256=' e manda no header. Se a assinatura não
    bater, é requisição forjada — rejeitar.
    """
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = signature_header.split("=", 1)[1]
    computed = hmac.new(app_secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, computed)
