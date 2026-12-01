"""Learn Center articles, part 2."""
from __future__ import annotations

from app.db.seed_helpers import article

ARTICLES_2 = [
    article(
        "account-takeover",
        "Account takeover: detect it early, recover fast",
        "Hijacked accounts are often quiet at first. Watch for the small changes.",
        """
## Why it matters
An attacker with access to your email can reset passwords for almost everything else, read statements, and impersonate you to your contacts.

## Early signals
You are signed out unexpectedly. A password you know stops working. Messages you did not send appear in your sent folder. Friends receive odd requests from your account. Forwarding rules or recovery addresses exist that you never added. Security alerts mention a new device or location.

## Recovery steps
From a clean device, reset the password and revoke active sessions. Check forwarding rules, connected apps and recovery options, then remove anything unfamiliar. Turn on multi-factor authentication. If money moved, contact your bank and the platform immediately; speed matters more than embarrassment.

## Prevent a repeat
Unique passwords, MFA, and a review of app permissions every few months make a second takeover much harder.
""",
        difficulty="intermediate",
        minutes=6,
        signs=(
            "Unexpected sign-out or password reset",
            "Sent messages you did not write",
            "New forwarding rules or recovery addresses",
            "Security alerts for unknown devices",
        ),
        tips=(
            "Reset from a device you trust and revoke all sessions.",
            "Check forwarding and app permissions after a takeover.",
            "Report money loss to your bank the same day.",
        ),
        takeaways=(
            "Email is the master key; protect it first.",
            "After recovery, audit settings, not just the password.",
        ),
        examples=("A typosquatted webmail login page capturing a password and live session token.",),
    ),
    article(
        "payments",
        "Online payments: reducing what a mistake can cost",
        "Use payment methods that limit exposure and verify payees out of band.",
        """
## Prefer limited-exposure methods
Credit cards usually offer chargeback rights. Virtual cards can be limited to one merchant. Bank transfers are fast but effectively irreversible, so they deserve more verification, not less.

## Verify new payees
Before paying a new supplier, landlord or contractor, confirm the account details using a phone number you already had. Invoice fraud often arrives as a genuine-looking email with changed bank details.

## Avoid entering card details after a link
Payment pages reached from messages are a common harvesting pattern. Use the merchant's app or type the address. Check that the checkout is served over HTTPS and that the merchant name on the confirmation matches.

## Keep records
Save receipts and references. If a payment goes wrong, your bank and the platform will ask for exact times, amounts and reference numbers.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Request to pay by transfer to a personal account",
            "Changed bank details on a known invoice",
            "Checkout page reached from a message link",
            "Pressure to pay before verification",
        ),
        tips=(
            "Verify new account details by phone.",
            "Use virtual cards for unfamiliar merchants.",
            "Keep receipts and transaction references.",
        ),
        takeaways=(
            "Transfers are hard to reverse; verify extra.",
            "The payment method determines your recovery options.",
        ),
        examples=("A supplier's email thread hijacked to insert new account details.",),
    ),
    article(
        "banking-scams",
        "Banking scams: how fraud really reaches your account",
        "Most banking fraud starts with a message, call or app, not with the bank's systems failing.",
        """
## Common approaches
- A call claiming your account is compromised and asking you to move money to a "safe account".
- A fake bank app installed from outside the official store.
- A message asking you to confirm a transaction by reading out a code.
- SIM-swap fraud that intercepts your SMS codes.

## What real banks do not do
They do not ask for your full password or PIN, they do not ask you to read out one-time codes, and they do not ask you to transfer money to keep it safe. A "safe account" is a scam concept.

## Protect your account
Use the bank's official app, enable transaction notifications, set limits, and use app-based authentication rather than SMS where possible. Add a SIM PIN with your carrier.

## If it happens
Call the official fraud number on your card or website immediately. Report the receiving account, keep evidence, and change passwords from a clean device.
""",
        difficulty="beginner",
        minutes=6,
        signs=(
            "Anyone asking you to move money to a 'safe account'",
            "Requests for codes or PINs",
            "App download links sent by message",
            "A sudden loss of mobile signal before a code arrives",
        ),
        tips=(
            "Call the number printed on your card, not one provided by the caller.",
            "Enable transaction alerts.",
            "Ask your carrier for a SIM PIN.",
        ),
        takeaways=(
            "No legitimate bank needs your code or a transfer to protect funds.",
            "Speed of reporting limits losses.",
        ),
        examples=("A caller claiming a fraudulent loan and offering to 'reverse' it for a fee.",),
    ),
    article(
        "fake-jobs",
        "Fake jobs: offers that cost you money",
        "Real employers pay you. A recruitment process that requires payment is a scam.",
        """
## How the scam works
A convincing recruiter offers a role, sometimes after a short chat-only interview. Then come the costs: training materials, equipment, a background check, visa processing, or a "refundable" deposit. Some variants send a fake cheque and ask you to forward part of it.

## Warning signs
Interviews only in chat apps. A salary far above the market for the stated experience. Requests for your bank login rather than account details for payroll. Any payment request before your first salary.

## Protect yourself
Verify the company's domain and call the published number. Look up the recruiter on the company website, not just the message. Never pay to be employed, and never accept or forward an unexpected cheque.

## If you shared documents
Contact your bank, monitor your credit, and warn the impersonated company so they can publish a notice.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Payment required for training, equipment or checks",
            "Interview only by chat",
            "Salary far above market rate",
            "Cheque to deposit and forward part of",
        ),
        tips=(
            "Verify the recruiter on the company's official site.",
            "Never pay for a job offer.",
            "Do not forward money from an unexpected cheque.",
        ),
        takeaways=(
            "Employment should never require an upfront fee.",
            "Cheque overpayment scams make you liable.",
        ),
        examples=("A 'remote assistant' role requiring a ₦25,000 equipment deposit.",),
    ),
    article(
        "investment-scams",
        "Investment scams: guaranteed returns are the tell",
        "If returns are promised and risk is denied, the offer is the risk.",
        """
## The pattern
An invitation arrives through a friend, a group chat or an advert. A polished dashboard shows steady growth. Small withdrawals work, so trust grows. Larger withdrawals require "tax", "verification" or a "minimum balance", and the money never arrives.

## What to check
Is the platform registered with a financial regulator in your country? Can you find independent reporting about it? Are deposits sent to a company account or a personal one? Does anyone in the group ever describe a loss?

## Red flags
Guaranteed daily percentages, countdown timers, referral pressure, fake celebrity endorsements, and support that moves to private chats.

## If you are caught
Stop depositing. Save screenshots and transaction references, report to the regulator and police, and tell your bank. Do not pay "release fees" to recover funds; recovery-fee scams target victims twice.
""",
        difficulty="intermediate",
        minutes=6,
        signs=(
            "Guaranteed or fixed daily returns",
            "Withdrawals blocked pending new payments",
            "Deposits to personal accounts",
            "Pressure to recruit friends",
        ),
        tips=(
            "Check regulatory registration independently.",
            "Refuse any 'release fee' to withdraw.",
            "Report to the regulator and your bank.",
        ),
        takeaways=(
            "Legitimate investments disclose risk and are regulated.",
            "Early withdrawals are bait, not proof.",
        ),
        examples=("A 'trading bot' group showing 8% daily returns and demanding a 20% withdrawal tax.",),
    ),
    article(
        "social-media-scams",
        "Social media scams: giveaways, DMs and clones",
        "Social platforms combine reach, trust and weak identity checks. That is exactly what scammers need.",
        """
## Frequent patterns
- Prize and giveaway messages asking for a fee or delivery details.
- Cloned profiles of friends asking for money or codes.
- Fake support accounts replying to complaints.
- Romance and friendship scams building trust over weeks.
- "Investment mentors" moving conversations to private chats.

## Verify before acting
Contact the person through a channel you already had. Check account age, posting history and follower quality. Real platforms do not ask for a fee to release a prize, and support never asks for your password.

## Reduce exposure
Limit public contact details, review who can message you, and avoid posting travel plans or documents. Report and block impersonating accounts; platforms remove them faster when reports are specific.

## If money was sent
Contact your bank immediately, report the account, and report the profile. Preserve screenshots before blocking.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Prize requiring a fee or card details",
            "A friend's new account asking for money",
            "Support account in DMs asking for login details",
            "Move to a private chat immediately",
        ),
        tips=(
            "Verify friends via a known phone number.",
            "Never pay to receive a prize.",
            "Report impersonation with screenshots.",
        ),
        takeaways=(
            "Popularity signals are easy to fake.",
            "Slow-building trust is still a tactic.",
        ),
        examples=("A cloned profile of a relative messaging 'I'm stranded, send money'.",),
    ),
]
