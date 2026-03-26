from app.utils.enums import EscrowStatus


ALLOWED_TRANSITIONS = {

    # Initial creation
    EscrowStatus.CREATED: [
        EscrowStatus.PAYMENT_PENDING
    ],

    # Waiting for payment
    EscrowStatus.PAYMENT_PENDING: [
        EscrowStatus.DEPOSITED
    ],

    # Money deposited
    EscrowStatus.DEPOSITED: [
        EscrowStatus.REPORT_SHARED,
        EscrowStatus.DISPUTED
    ],

    # Report shared with buyer
    EscrowStatus.REPORT_SHARED: [
        EscrowStatus.BUYER_CONFIRMED,
        EscrowStatus.SELLER_CONFIRMED,
        EscrowStatus.DISPUTED
    ],

    # Buyer confirmed
    EscrowStatus.BUYER_CONFIRMED: [
        EscrowStatus.READY_FOR_RELEASE,
        EscrowStatus.DISPUTED
    ],

    # Seller confirmed
    EscrowStatus.SELLER_CONFIRMED: [
        EscrowStatus.READY_FOR_RELEASE,
        EscrowStatus.DISPUTED
    ],

    # Ready to release
    EscrowStatus.READY_FOR_RELEASE: [
        EscrowStatus.RELEASED,
        EscrowStatus.REFUNDED,
        EscrowStatus.FORFEITED,
        EscrowStatus.DISPUTED
    ],

    # Dispute raised
    EscrowStatus.DISPUTED: [
        EscrowStatus.RESOLVED
    ],

    # Dispute resolved
    EscrowStatus.RESOLVED: [
        EscrowStatus.RELEASED,
        EscrowStatus.REFUNDED
    ],

    # Terminal states
    EscrowStatus.RELEASED: [],
    EscrowStatus.REFUNDED: [],
    EscrowStatus.FORFEITED: []
}