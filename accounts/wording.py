"""The words a parent or tutor agrees to, by version. A stored agreement names its
version, so a version that anyone has agreed to is never edited: add another.

THESE ARE DRAFTS. The user and a lawyer have not read them, and accounts can't be
turned on for real until final ones replace them (``accounts.setup``).
"""

from __future__ import annotations

CONSENT: dict[str, tuple[str, ...]] = {
    "consent-draft-1": (
        "I am this student's parent or legal guardian, and I am 18 or older.",
        "I agree that Chunking Tools ([SELLER NAME, STREET ADDRESS]) may keep this "
        "student's profile: a nickname, the student's email address if one is given, "
        "and a record of which maths questions they got right or wrong, with the dates "
        "and where each came from.",
        "It is used to show the student what to practise next, and to show the results "
        "to me and to any tutor I allow. It is not sold or used for advertising. It "
        "is kept in South Africa.",
        "Chunking Tools also keeps my email address, and the date and wording of this "
        "agreement, as proof that I agreed.",
        "I don't have to agree. The free pages work without it. I can see, download, "
        "correct or delete the profile at any time, and deleting it takes back this "
        "agreement.",
        "I can read the full privacy policy at [LINK], and complain to the Information "
        "Regulator.",
    ),
}
CONSENT_NOW = "consent-draft-1"

# for a student who says they are 18 or over, and so agrees for themselves
ADULT_CONSENT: dict[str, tuple[str, ...]] = {
    "adult-draft-1": (
        "I am 18 or older, and this profile is for my own practice.",
        "I agree that Chunking Tools ([SELLER NAME, STREET ADDRESS]) may keep my "
        "profile: a nickname, my email address, and a record of which maths questions "
        "I got right or wrong, with the dates and where each came from.",
        "It is used to show me what to practise next, and to show the results to any "
        "tutor I allow. It is not sold or used for advertising. It is kept in South "
        "Africa.",
        "Chunking Tools also keeps the date and wording of this agreement, as proof "
        "that I agreed.",
        "I don't have to agree. The free pages work without it. I can see, download, "
        "correct or delete the profile at any time, and deleting it takes back this "
        "agreement.",
        "I can read the full privacy policy at [LINK], and complain to the Information "
        "Regulator.",
    ),
}
ADULT_CONSENT_NOW = "adult-draft-1"

TUTOR_TERMS: dict[str, tuple[str, ...]] = {
    "tutor-draft-1": (
        "I am 18 or older, and I tutor or teach the students I invite.",
        "I only type in a parent's address when that parent knows I am doing so.",
        "I use a student's results only to help that student. I don't pass them on.",
        "The parent or the student can end my access at any time.",
        "If I think someone else got into my account, I tell Chunking Tools at once.",
    ),
}
TUTOR_TERMS_NOW = "tutor-draft-1"
