"""emails.py

WHAT: Five synthetic support emails. No real customers, no real data.
WHY:  Traces record message content in this demo, so the inputs must be safe to store and share.
GOAL: A small, varied set: two routine, one vague, one suspended account, one refund request.
"""

EMAILS = [
    {
        "sender": "Priya Nair <priya.nair@fabrikam.com>",
        "subject": "Invoices not syncing since Monday",
        "body": "Hello,\n\nSince Monday none of our invoices have been syncing to our finance system. "
                "Month-end close is on Friday. Can you help?\n\nPriya Nair\nFinance Systems, Fabrikam",
    },
    {
        "sender": "Sam <sam.t84@gmail.com>",
        "subject": "URGENT",
        "body": "it's broken, please fix asap",
    },
    {
        "sender": "Marcus Lee <marcus.lee@northwind.com>",
        "subject": "Whole team locked out, board demo in an hour",
        "body": "Hi,\n\nOur whole team is locked out and we have a board demo in an hour. "
                "Please help.\n\nMarcus Lee\nOperations Director, Northwind",
    },
    {
        "sender": "Elena Rossi <elena.rossi@contoso.com>",
        "subject": "Charged twice last month, refund please",
        "body": "Hello,\n\nWe were charged twice for last month's invoice. Can we get a refund "
                "for the duplicate charge?\n\nElena Rossi\nAccounts Payable, Contoso",
    },
    {
        "sender": "Dev Patel <dev.patel@contoso.com>",
        "subject": "SSO login errors for a few users",
        "body": "Hi,\n\nA few of our users are getting SSO login errors since this morning. "
                "Everyone else can sign in. Can you help?\n\nDev Patel\nIT Administrator, Contoso",
    },
]


def as_text(email: dict) -> str:
    """The message exactly as the agent sees it: headers, then the body."""
    return f"From: {email['sender']}\nSubject: {email['subject']}\n\n{email['body']}"
