"""Education categories, daily tips and Threat Watch seed content."""
from __future__ import annotations

EDUCATION_CATEGORIES = [
    ("phishing", "Phishing", "Spot fraudulent messages that try to steal credentials.", "mail"),
    ("social-engineering", "Social Engineering", "Understand manipulation tactics beyond technology.", "users"),
    ("qr-phishing", "QR Phishing", "Stay safe when scanning codes in the physical world.", "qr-code"),
    ("fake-websites", "Fake Websites", "Recognise cloned and typosquatted sites.", "globe"),
    ("suspicious-links", "Suspicious Links", "Check a link before you click it.", "link"),
    ("passwords", "Password Security", "Build passwords and passphrases that hold up.", "key"),
    ("account-takeover", "Account Takeover", "Detect and recover from hijacked accounts.", "user-x"),
    ("payments", "Online Payment Safety", "Pay online without exposing your money or card.", "credit-card"),
    ("banking-scams", "Banking Scams", "Know how bank fraud really starts.", "landmark"),
    ("fake-jobs", "Fake Jobs", "Avoid recruitment scams and fake offers.", "briefcase"),
    ("investment-scams", "Investment Scams", "Recognise unrealistic returns and pressure.", "trending-up"),
    ("social-media-scams", "Social Media Scams", "Handle impersonation, giveaways and DMs safely.", "share-2"),
    ("email-security", "Email Security", "Verify senders and attachments before acting.", "mail-check"),
    ("mobile-security", "Mobile Security", "Protect the device that holds your life.", "smartphone"),
    ("privacy", "Privacy", "Limit what strangers can learn about you.", "lock"),
    ("safe-browsing", "Safe Browsing", "Browse with fewer surprises.", "compass"),
    ("mfa", "Multi-Factor Authentication", "Add a second lock to important accounts.", "shield-check"),
    ("identity-protection", "Identity Protection", "Respond when your identity is misused.", "fingerprint"),
    ("public-wifi", "Public Wi-Fi", "Use shared networks without leaking data.", "wifi"),
    ("scam-messages", "Scam Messages", "Filter fraud from SMS and chat apps.", "message-square"),
    ("malware", "Malware Awareness", "Understand malicious software and how it spreads.", "bug"),
    ("delivery-scams", "Delivery Scams", "Handle fake parcel and customs messages.", "package"),
    ("online-impersonation", "Online Impersonation", "Spot fake profiles and cloned accounts.", "user-check"),
]

TIPS = [
    "Type the address of your bank or email provider instead of tapping links in messages.",
    "A code sent by SMS or email is a key to your account. Never share it in a chat or call.",
    "Check the domain immediately before the first single slash, not the words in the middle.",
    "If an offer demands action within minutes, it is designed to stop you thinking. Pause.",
    "Use a unique password for your email account; it can reset every other account.",
    "Turn on multi-factor authentication for email, banking and social accounts first.",
    "Scammers can spoof the sender name in an SMS. Judge the link, not the name.",
    "Download apps only from the official store listing linked from the company's own website.",
    "Before paying a new supplier or landlord, confirm the account details by phone.",
    "QR codes on posters and stickers can be pasted over legitimate ones. Check the printed code.",
    "A job offer that asks you to pay for training, equipment or a background check is a red flag.",
    "Backups protect you from ransomware only if they are offline or versioned. Test a restore.",
    "Lock your SIM with a carrier PIN to make number-porting fraud harder.",
    "Never install software because a pop-up told you your device is infected.",
    "Review app permissions quarterly and remove access that no longer makes sense.",
    "Treat unexpected password-reset emails as a warning, not just noise. Check your account.",
    "Use a password manager so you can keep long, unique passwords for every account.",
    "Public Wi-Fi without a password is not automatically unsafe, but HTTPS still matters.",
    "Verify a charity independently before donating after a disaster or trending news event.",
    "If you were tricked, report it quickly. Speed limits the damage and helps recovery.",
]

THREATS = [
    {
        "title": "Fake delivery and customs messages are surging",
        "category": "Delivery scams",
        "summary": (
            "Messages claim a parcel is held and ask for a small fee or address confirmation. "
            "The links lead to credential-harvesting pages that imitate courier brands."
        ),
        "content": (
            "LinkGuard has observed a recurring pattern in user reports: a text or email claims a "
            "parcel cannot be delivered and asks for a small payment. The fee is not the goal; the "
            "payment page collects card details, and the confirmation page collects a one-time code.\n\n"
            "Treat unexpected delivery messages as unverified. Open the courier's official app or "
            "website and track the parcel there. No legitimate courier needs your card PIN or a "
            "one-time code to release a parcel."
        ),
        "severity": "high",
        "source_name": "LinkGuard Education Team",
        "precautions": [
            "Track parcels through the courier's official app, not links in the message.",
            "Never enter card PINs or one-time codes on a delivery page.",
            "Check the sender's domain and the destination domain separately.",
        ],
    },
    {
        "title": "QR codes pasted over legitimate payment points",
        "category": "QR phishing",
        "summary": (
            "Attackers place stickers with their own QR codes over parking meters, donation boxes "
            "and restaurant tables, redirecting payments to attacker-controlled accounts."
        ),
        "content": (
            "Because a QR code is unreadable to humans, replacing one is quick and hard to notice. "
            "LinkGuard recommends previewing every decoded destination before paying, and comparing "
            "the payee name shown by your banking app with the organisation you intend to pay.\n\n"
            "If the payee name is a personal account when you expect a company, stop. If the page "
            "asks for a banking app login rather than a normal transfer, stop."
        ),
        "severity": "high",
        "source_name": "LinkGuard Education Team",
        "precautions": [
            "Preview the URL before opening any QR code.",
            "Confirm the payee name in your banking app matches the organisation.",
            "Report tampered stickers to the venue and the payment provider.",
        ],
    },
    {
        "title": "Remote-access apps used in fake support calls",
        "category": "Technical support fraud",
        "summary": (
            "Callers impersonate support staff and persuade victims to install remote-access tools, "
            "then move money from visible banking apps."
        ),
        "content": (
            "Remote-support software is legitimate, but no real support team calls you unprompted "
            "about a virus and asks to connect to your device. Once connected, the attacker can view "
            "screens, read messages and control banking sessions.\n\n"
            "Hang up and call the organisation using the number on its official website or card. "
            "Uninstall any remote-access app you were persuaded to install and change your passwords "
            "from a different device."
        ),
        "severity": "critical",
        "source_name": "LinkGuard Education Team",
        "precautions": [
            "Never install remote-access tools for an unsolicited caller.",
            "Hang up and call back on an official number.",
            "If you installed one, disconnect, uninstall and change passwords elsewhere.",
        ],
    },
    {
        "title": "Fake investment groups on messaging apps",
        "category": "Investment fraud",
        "summary": (
            "Invitation-only chat groups show staged profits and pressure members to deposit quickly "
            "through a link. Withdrawals are blocked once deposits grow."
        ),
        "content": (
            "These schemes borrow the language of real trading platforms but operate on look-alike "
            "websites. Early small withdrawals are allowed to build trust; larger withdrawals require "
            "'tax' or 'verification' payments and never complete.\n\n"
            "Check whether the platform is registered with your country's financial regulator. Be "
            "wary of guaranteed returns, countdown timers and groups where nobody ever reports a loss."
        ),
        "severity": "high",
        "source_name": "LinkGuard Education Team",
        "precautions": [
            "Verify registration with the relevant financial regulator.",
            "Never send funds to a personal account for an investment.",
            "Treat screenshots of profits as unverifiable marketing.",
        ],
    },
    {
        "title": "Account-verification scams targeting social media",
        "category": "Impersonation",
        "summary": (
            "Fake 'verified' accounts ask users to confirm ownership through a link that steals the "
            "session token or password."
        ),
        "content": (
            "The message usually claims your account has been reported or is eligible for a badge, "
            "and includes a link to a look-alike login page. Some variants ask you to forward a code "
            "instead of visiting a site.\n\n"
            "Platforms do not request verification through chat messages, and they never need your "
            "password or a login code. Check account status inside the app itself, and enable "
            "multi-factor authentication."
        ),
        "severity": "medium",
        "source_name": "LinkGuard Education Team",
        "precautions": [
            "Never share login codes in a chat.",
            "Check account status only inside the official app.",
            "Report and block the impersonating account.",
        ],
    },
]
