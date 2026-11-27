import logging
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from .webhook import (handle_paystack_webhook,handle_flutterwave_webhook)
from .exceptions import (ProviderAuthenticationError,ProviderResponseError,ProviderError)


logger = logging.getLogger(__name__)

@csrf_exempt
@require_POST
def paystack_webhook_view(request):

    try:

        result = handle_paystack_webhook(
            payload=request.body,
            signature=request.headers.get(
                "x-paystack-signature"
            ),
        )

        return JsonResponse(
            {
                "status": "success",
                "message": result["message"],
            },
            status=200,
        )

    except ProviderAuthenticationError:

        logger.warning(
            "Paystack webhook authentication failed."
        )

        return JsonResponse(
            {
                "status": "error",
                "message": "Invalid webhook signature.",
            },
            status=401,
        )

    except ProviderResponseError:

        logger.exception(
            "Paystack webhook payload processing failed."
        )

        return JsonResponse(
            {
                "status": "error",
                "message": "Invalid webhook payload.",
            },
            status=400,
        )

    except ProviderError:

        logger.exception(
            "Paystack provider communication failed."
        )

        return JsonResponse(
            {
                "status": "error",
                "message": "Webhook processing temporarily failed.",
            },
            status=503,
        )

    except Exception:

        logger.exception(
            "Unexpected Paystack webhook error."
        )

        return JsonResponse(
            {
                "status": "error",
                "message": "Webhook processing failed.",
            },
            status=500,
        )

@csrf_exempt
@require_POST
def flutterwave_webhook_view(request):

    try:

        result = handle_flutterwave_webhook(
            payload=request.body,
            signature=request.headers.get(
                "verif-hash"
            ),
        )

        return JsonResponse(
            {
                "status": "success",
                "message": result["message"],
            },
            status=200,
        )

    except ProviderAuthenticationError:

        logger.warning(
            "Flutterwave webhook authentication failed."
        )

        return JsonResponse(
            {
                "status": "error",
                "message": "Invalid webhook signature.",
            },
            status=401,
        )

    except ProviderResponseError:

        logger.exception(
            "Flutterwave webhook payload processing failed."
        )

        return JsonResponse(
            {
                "status": "error",
                "message": "Invalid webhook payload.",
            },
            status=400,
        )

    except ProviderError:

        logger.exception(
            "Flutterwave provider communication failed."
        )

        return JsonResponse(
            {
                "status": "error",
                "message": "Webhook processing temporarily failed.",
            },
            status=503,
        )

    except Exception:

        logger.exception(
            "Unexpected Flutterwave webhook error."
        )

        return JsonResponse(
            {
                "status": "error",
                "message": "Webhook processing failed.",
            },
            status=500,
        )
