"""Learn Center articles, part 1."""
from __future__ import annotations

from app.db.seed_helpers import article

ARTICLES_1 = [
    article(
        "phishing",
        "Phishing: how fake messages steal real accounts",
        "Phishing is a fraudulent message designed to make you hand over a password, code or payment. Learn the patterns before you click.",
        """
## Why it matters
Most account takeovers start with a message, not a technical exploit. One convincing page and a typed password is enough.

## How the attack works
Attackers copy a brand's login page onto a look-alike domain, then send a message that creates a reason to visit it: a delivery problem, a locked account, a shared document. The page captures what you type and often forwards you to the real site so nothing feels wrong.

## What good looks like
Legitimate organisations do not ask for passwords, card PINs or one-time codes by message. They also do not threaten immediate closure by link. When a message creates urgency, verify it through the app or a phone number you already trust.

## If you already clicked
Change the password from a different device, sign out other sessions, enable multi-factor authentication and check forwarding rules on your email account.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Unexpected urgency or a threat to close your account",
            "A link whose domain is slightly different from the official one",
            "A request for a password, PIN or one-time code",
            "A generic greeting instead of your name",
        ),
        tips=(
            "Open the service from a bookmark or by typing its address.",
            "Never enter a code that arrived by SMS into a page reached from a link.",
            "Report the message, then delete it.",
        ),
        takeaways=(
            "Phishing targets trust and urgency, not technical skill.",
            "Verify through a channel you chose, not one the message gave you.",
        ),
        examples=(
            "A text claiming your bank card is blocked, linking to 'secure-login-bank.help'.",
            "An email with a shared document that opens a Microsoft-styled login page.",
        ),
    ),
    article(
        "social-engineering",
        "Social engineering: when the attack talks to you",
        "Manipulation works by borrowing authority, familiarity or fear. Recognising the script is the defence.",
        """
## Why it matters
A caller who knows your name, your bank and your last transaction sounds credible. That information is often gathered from breaches, social media or earlier conversations.

## Common scripts
- **Authority**: "I'm from the fraud team, we detected a payment."
- **Familiarity**: "It's me, I've changed my number, can you help with a transfer?"
- **Fear**: "Your account will be frozen in ten minutes."
- **Helpfulness**: a small favour that grows into access or money.

## What to do
Stop the conversation and verify independently. Call the organisation using the number on your card or official website. Ask a family member to call your friend's old number. Attackers depend on you staying in the conversation, so leaving it is a valid defence.

## Remember
Real staff never need your password, a code read aloud, or remote access to your device to help you. If a request only makes sense if you hurry, it is designed to prevent verification.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Someone creates urgency and discourages you from checking",
            "A request to keep the conversation secret",
            "Payment or credentials requested by chat or phone",
            "Refusal to use an official callback number",
        ),
        tips=(
            "Hang up and call back on a number you look up yourself.",
            "Ask a second person before moving money.",
            "Do not confirm codes, passwords or account balances to callers.",
        ),
        takeaways=(
            "Verification is the whole defence; make it independent.",
            "Politeness is not a security control.",
        ),
        examples=(
            "'Mum, this is my new number, please send airtime urgently.'",
            "A supplier emails new bank details just before an invoice is due.",
        ),
    ),
    article(
        "qr-phishing",
        "QR phishing: safe scanning habits",
        "A QR code is just a link you cannot read. Treat it like any other untrusted URL.",
        """
## Why it matters
QR codes appear on posters, menus, invoices and packaging. An attacker can print a sticker with their own code and place it over the real one, and you cannot see the difference.

## How it works
The code usually opens a look-alike payment or login page. Some codes start a Wi-Fi join, a phone call, or a payment app deep link instead of a website. Previewing the destination turns an invisible action into a visible one.

## Practical rules
Preview the link before opening it. Prefer scanning with an app that shows the destination, such as LinkGuard. Pay attention to the payee name in your banking app; a personal name where you expect a company is a stop signal.

## If a code looks suspicious
Do not open it. Tell the venue or the organisation that published it, and keep a photo so the tampering can be investigated. LinkGuard never opens a decoded destination automatically.
""",
        difficulty="beginner",
        minutes=4,
        signs=(
            "A sticker placed over printed material",
            "A URL shortener or unusual domain in the preview",
            "A login page reached from a code on a poster",
            "A personal payee name for a business payment",
        ),
        tips=(
            "Preview the destination before opening.",
            "Check the payee name inside your banking app.",
            "Use camera scanning only on codes you can see are intact.",
        ),
        takeaways=(
            "QR codes hide their destination; always preview it.",
            "Physical tampering is the attack, so inspect the sticker.",
        ),
        examples=(
            "A parking meter QR code leading to a wallet transfer instead of the city portal.",
        ),
    ),
    article(
        "fake-websites",
        "Fake websites: spotting clones and look-alikes",
        "Cloned sites can look pixel-perfect. The address bar is the part they cannot fully copy.",
        """
## Why it matters
A copy of a login page costs an attacker minutes, and most visitors never check the domain.

## How clones are built
Attackers register a domain that is close to a real one: an extra word, a different ending, a hyphen, or a swapped character. They copy the design, sometimes loading assets directly from the real site so it looks authentic, and point the form at their own server.

## What to check
Read the domain from right to left, up to the first single slash. Confirm the padlock means an encrypted connection, not that the site is trustworthy. Look for a missing account-recovery flow, broken links and forms that ask for more than the real service ever would.

## Safer path
Reach the service by typing its address or using a bookmark. If you must inspect a suspicious site, use LinkGuard first and review the findings rather than entering data.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Domain differs by a word, hyphen or character",
            "Password form on a page you reached from a message",
            "Broken navigation or images that fail to load",
            "Requests for card details the real service never asks for",
        ),
        tips=(
            "Check the registrable domain, not the subdomain.",
            "Use bookmarks for banking and email.",
            "Scan first when a link is unexpected.",
        ),
        takeaways=(
            "HTTPS does not prove identity; the domain does.",
            "Copycats rely on you not reading the address bar.",
        ),
        examples=(
            "paypal-secure-login.example instead of paypal.com",
            "A clone using a different country-code domain.",
        ),
    ),
    article(
        "suspicious-links",
        "Suspicious links: a thirty-second check",
        "A repeatable routine for deciding whether a link deserves a click.",
        """
## The routine
1. Who sent it, and were you expecting it?
2. What domain does it actually point to?
3. Does the destination match the brand and the reason given?
4. Is the message using urgency to skip these questions?

## Reading a URL
Ignore the words before the registrable domain. In `login.bank.com.secure-check.info`, the real site is `secure-check.info`. Subdomains can be named anything, including a brand name. Look at the last two labels, accounting for country suffixes such as `.com.ng`.

## Link shorteners and redirect parameters
Short links hide the target. Parameters such as `?url=`, `?next=` or `?redirect=` turn a trusted domain into a stepping stone. LinkGuard traces these redirects and re-validates every hop.

## When in doubt
Open the organisation's app instead. If the link is genuinely from them, the same action will be available there. Never authenticate through a link you did not request.
""",
        difficulty="intermediate",
        minutes=6,
        signs=(
            "Brand name in the subdomain rather than the domain",
            "Shortener or redirect parameter in the link",
            "Punycode (xn--) or unusual characters",
            "Downloadable file instead of a web page",
        ),
        tips=(
            "Read the domain from right to left.",
            "Scan the link before opening it.",
            "Prefer the organisation's app over any link.",
        ),
        takeaways=(
            "Subdomains are free text and prove nothing.",
            "Redirect chains need re-checking at every hop.",
        ),
        examples=(
            "A link ending in .zip or .exe presented as an invoice.",
            "A 'shared document' link on a free hosting domain.",
        ),
    ),
    article(
        "passwords",
        "Passwords: length beats complexity theatre",
        "Use long, unique passwords and a manager. That combination removes most of the risk.",
        """
## What actually helps
Length and uniqueness. A long passphrase you can remember, used once, is stronger than a short string with symbols you reuse everywhere. Reuse is what turns one breach into ten compromised accounts.

## Use a password manager
A manager generates and stores unique passwords, so you only remember one strong master passphrase. Protect that master with multi-factor authentication and a recovery method you control.

## Turn on MFA
Even a stolen password is less useful when a second factor is required. Prefer an authenticator app or a hardware key over SMS where available.

## If a service is breached
Change that password immediately, change it anywhere you reused it, and sign out other sessions. Check whether the breached account can reset others through your email.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "The same password on multiple sites",
            "Passwords built from names, dates or keyboard patterns",
            "No second factor on your email account",
            "Password reset emails you did not request",
        ),
        tips=(
            "Use at least four unrelated words for a master passphrase.",
            "Give every account a unique password.",
            "Prioritise email and banking for MFA.",
        ),
        takeaways=(
            "Reuse turns one breach into many.",
            "A manager makes uniqueness practical.",
        ),
        examples=("One leaked shopping-site password letting an attacker into your email.",),
    ),
]
