from fastapi import Request
from fastapi.responses import JSONResponse


class PayperException(Exception):
    def __init__(self, message: str, status_code: int = 400):
        self.message = message
        self.status_code = status_code
        super().__init__(message)


class NotFoundError(PayperException):
    def __init__(self, resource: str = "Resource"):
        super().__init__(f"{resource} not found", status_code=404)


class ConflictError(PayperException):
    def __init__(self, message: str = "Conflict"):
        super().__init__(message, status_code=409)


class PaymentError(PayperException):
    def __init__(self, message: str = "Payment error"):
        super().__init__(message, status_code=402)


class PosError(PayperException):
    def __init__(self, message: str = "POS error"):
        super().__init__(message, status_code=502)


class ClaimExpiredError(PayperException):
    def __init__(self):
        super().__init__("Claim reservation has expired", status_code=410)


class ClaimConflictError(PayperException):
    def __init__(self):
        super().__init__("One or more items are already claimed", status_code=409)


class NoPaymentAccountError(PayperException):
    def __init__(self):
        super().__init__("Ödeme altyapısı bağlı değil", status_code=402)


class AllocationExceededError(PayperException):
    def __init__(self):
        super().__init__("Requested allocation exceeds the remaining share for this item", status_code=409)


class InvalidSplitError(PayperException):
    def __init__(self, message: str = "Invalid split parameters"):
        super().__init__(message, status_code=422)


class UnauthorizedError(PayperException):
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, status_code=401)


async def payper_exception_handler(request: Request, exc: PayperException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.message, "status_code": exc.status_code},
    )


async def generic_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "status_code": 500},
    )
