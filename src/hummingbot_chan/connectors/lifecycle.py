from enum import Enum


class OrderLifecycleStatus(Enum):
    PENDING_SUBMIT = "PENDING_SUBMIT"
    OPEN = "OPEN"
    FILLED = "FILLED"
    CANCELED = "CANCELED"
    REJECTED = "REJECTED"
