from src.nonprofit_service import choose_action


def test_donation_note_creates_receipt_action():
    action = choose_action("The donor asked for a receipt for her donation.", "donor-17")
    assert action.kind == "receipt"
    assert action.recipient == "donor-17"
