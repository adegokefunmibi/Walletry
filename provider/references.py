import uuid


def generate_payment_reference():
    return f"PAY-{uuid.uuid4().hex.upper()}"


def generate_refund_reference():
    return f"REF-{uuid.uuid4().hex.upper()}"
