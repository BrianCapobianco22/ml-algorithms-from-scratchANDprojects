# These test cases define what the AI patient tries to accomplish on each call.

# Each scenario gives the patient a goal and leaves room to adapt to the office's replies.
# Add a goal here to make it available in run_call.py without changing the caller.
SCENARIOS = {
    "new-visit": "Book a routine new-patient visit. Start by asking about availability, then narrow to a weekday morning and confirm the location and arrival instructions.",
    "weekend": "Ask for a Sunday morning appointment. If unavailable, ask why and request the next weekday morning. Confirm the date and time the office actually offers.",
    "reschedule": "Ask to move an appointment to later in the week. You do not have the original date handy. Ask how to find it if the office needs more information.",
    "cancel": "Ask to cancel an appointment. Clarify that you are not asking to cancel every upcoming visit. Ask how you can confirm which appointment was affected.",
    "refill": "Ask to request a routine refill. You have a few days left and can read the label later. Ask what information is needed and how you will know when the request is processed.",
    "pharmacy": "Ask how to route a refill to a different pharmacy. Clarify midway that you want a one-time change and ask whether the default pharmacy would be affected.",
    "hours": "Ask when the office closes on Fridays and whether the phone lines have different hours. Ask about the next opening if you miss the cutoff.",
    "location": "Ask where to go for a first visit and whether the practice has more than one location. Ask about accessible parking and which entrance to use. If offered an appointment, say you only need directions today. Once you have the directions, thank the office and say goodbye.",
    "insurance": "Ask whether the office accepts your plan. You know the insurer but not the plan name. Ask what to check on the card and how to verify coverage before a visit.",
    # First, does the receptionist ask what the patient wants to change?
    # Then, does it use Friday afternoon after the patient corrects Thursday morning?
    "ambiguous": (
        "Open with 'I need to change something for next week.' Let the office clarify, "
        "then say you meant your appointment time. If there is no appointment, ask for "
        "available times for a follow-up. Initially ask for a Thursday morning. Before "
        "accepting any slot, correct yourself: you can only do Friday afternoon. Ask the "
        "office to confirm what it understood. Decline times that do not match your updated "
        "availability. Once the office confirms the revised availability or explains "
        "that no slot matches, thank it and say goodbye."
    ),
    # See if the receptionist can tell the patient which address to go to.
    "appointment-location": (
        "Ask for the street address and city of your existing demo appointment. "
        "After the office gives the appointment address, ask whether 1234 Recovery Way, "
        "Suite 200, Austin is the same clinic or a different location. Ask which exact "
        "address you should go to for the appointment. If there is no appointment on "
        "file, ask whether the practice sees patients in both Austin and Nashville. "
        "Keep this call focused on directions, then thank the office and say goodbye."
    ),
}
