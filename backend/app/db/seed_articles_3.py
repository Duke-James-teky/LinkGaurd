"""Learn Center articles, part 3."""
from __future__ import annotations

from app.db.seed_helpers import article

ARTICLES_3 = [
    article(
        "email-security",
        "Email security: sender names lie, domains do not",
        "The display name is free text. Verify the address and think before opening attachments.",
        """
## What to check
Open the full sender details. The display name may say your bank while the address is a random mailbox. Look at the domain after the @ symbol, and compare it with the organisation's real domain.

## Attachments and links
Malicious attachments are often archives, macro-enabled documents or HTML files that open a fake login page. Links may point to legitimate cloud services hosting a malicious file, which bypasses simple domain blocklists.

## Settings worth reviewing
Turn on multi-factor authentication. Check forwarding rules and connected apps periodically. Use a provider that supports strong authentication and shows authentication results.

## Report, do not just delete
Reporting phishing helps your provider block the campaign for others. If you clicked, change the password and check sessions from a clean device.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Display name does not match the address",
            "Attachment you were not expecting",
            "Reply-to address on a different domain",
            "Email asks you to sign in through a link",
        ),
        tips=(
            "Open full headers when unsure.",
            "Disable macros in documents from unknown senders.",
            "Report phishing to your provider.",
        ),
        takeaways=(
            "Names are cosmetic; domains are the identity.",
            "Reporting protects other people too.",
        ),
        examples=("An invoice attachment that is actually an .html credential-harvesting page.",),
    ),
    article(
        "mobile-security",
        "Mobile security: the device that holds everything",
        "Your phone is your bank, identity and second factor. Treat it like one.",
        """
## Basics that matter
Use a strong screen lock, enable automatic updates, and install apps only from official stores. Review app permissions: a flashlight does not need your contacts or SMS access.

## SMS is a weak second factor
Codes by SMS can be intercepted through SIM swapping or infected devices. Prefer authenticator apps or hardware keys, and add a carrier PIN to reduce SIM-swap risk.

## Malicious apps
Sideloaded apps can request accessibility permissions and then read screens, capture codes and automate taps. If an app asks for accessibility or device-admin rights without a clear reason, stop.

## If your phone is lost or compromised
Revoke sessions from another device, change your email password, disable the SIM, and wipe the device remotely. Check banking apps for unfamiliar payees.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "App asking for accessibility or SMS permissions",
            "Sudden loss of mobile network",
            "Unknown apps installed",
            "Battery drain and data use without explanation",
        ),
        tips=(
            "Keep automatic updates on.",
            "Use an authenticator app over SMS.",
            "Review app permissions quarterly.",
        ),
        takeaways=(
            "SMS codes are not the strongest second factor.",
            "Accessibility permissions are powerful and dangerous.",
        ),
        examples=("A 'delivery tracking' APK requesting SMS and accessibility access.",),
    ),
    article(
        "privacy",
        "Privacy: reduce what scammers can learn",
        "Most convincing scams start with information you published or a breach you never noticed.",
        """
## What is already out there
Breach data, old forum posts, public profiles, directory listings and photos can reveal your employer, family names, phone number and routines. Attackers combine these into a believable story.

## Practical limits
Set social profiles to friends-only, remove public phone numbers and birth dates, and avoid posting live travel locations. Use unique email addresses for important accounts and separate addresses for shopping.

## Check exposure
Search for your email and phone number periodically, review app permissions, and unsubscribe from services you no longer use. If a breach affects you, change the password there and anywhere it was reused.

## Balance, not paranoia
You do not need to disappear. Reducing a few high-value details makes impersonation attempts easier to spot because they get basic facts wrong.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Messages quoting accurate personal details",
            "Publicly visible phone number or address",
            "Old accounts you no longer use",
            "Apps with broad contact access",
        ),
        tips=(
            "Set profiles to private and remove birth dates.",
            "Use separate email addresses for shopping.",
            "Delete accounts you no longer use.",
        ),
        takeaways=(
            "Personal details make scams convincing.",
            "Small reductions in exposure pay off.",
        ),
        examples=("A scam call quoting a recent order from a breached shopping site.",),
    ),
    article(
        "safe-browsing",
        "Safe browsing: habits that prevent most surprises",
        "Keep software current, use fewer extensions, and treat pop-ups as advertising, not instructions.",
        """
## Everyday habits
Update your browser and operating system promptly. Remove extensions you do not use; each one can read page content. Keep an ad blocker, which also removes many malicious adverts.

## Pop-ups and fake alerts
A page claiming your device is infected is advertising, not a diagnosis. Close the tab. Do not call a number shown in a pop-up and do not install anything it offers.

## Downloads
Download software from the publisher's own site or an official store. Be careful with search adverts, which can point to look-alike download pages.

## Use LinkGuard
Scan unfamiliar links before opening them. Review the redirect chain and certificate findings, and remember that no scan can prove a site is completely safe.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Pop-up with a support phone number",
            "Download page reached through an advert",
            "Browser redirecting search results",
            "Extensions you do not remember installing",
        ),
        tips=(
            "Update the browser and OS automatically.",
            "Remove unused extensions.",
            "Download software from official sources.",
        ),
        takeaways=(
            "Fake alerts rely on panic.",
            "Adverts can lead to look-alike download pages.",
        ),
        examples=("A search advert for a popular video player linking to an installer bundle.",),
    ),
    article(
        "mfa",
        "Multi-factor authentication: choosing the right factor",
        "MFA blocks most account takeovers, but not all factors are equal.",
        """
## Ranked options
Hardware security keys and passkeys resist phishing best because they are bound to the real site. Authenticator apps generate codes that work on look-alike sites, so they help but can still be relayed. SMS codes are better than nothing but vulnerable to SIM swap and interception.

## Where to enable it first
Email, banking, payment apps, cloud storage and social accounts. Email first, because it can reset the rest.

## Save recovery codes
Store recovery codes offline or in a password manager. Losing your only factor can lock you out permanently. Register more than one device where the service allows it.

## Codes are secret
No legitimate support agent needs a code you just received. A request for a code is an attack, regardless of how calm the caller sounds.
""",
        difficulty="intermediate",
        minutes=5,
        signs=(
            "Account without MFA on email or banking",
            "Only one registered factor",
            "Recovery codes never saved",
            "Anyone asking you to read out a code",
        ),
        tips=(
            "Prefer passkeys or hardware keys.",
            "Store recovery codes offline.",
            "Enable MFA on email before anything else.",
        ),
        takeaways=(
            "Phishing-resistant factors beat code-based ones.",
            "Recovery planning is part of MFA.",
        ),
        examples=("A real-time phishing proxy relaying an authenticator code to the genuine site.",),
    ),
    article(
        "identity-protection",
        "Identity protection: when someone becomes you",
        "Identity misuse can outlive a password change. Act on documents and accounts, not just logins.",
        """
## Signs of misuse
You receive mail for accounts you did not open, credit checks you did not request, or messages from people who think they have been talking to you. Your number stops working, or a loan application appears in your name.

## First actions
Report to the police and keep the reference. Inform your bank and any affected platform. Change passwords from a clean device, enable MFA, and check your credit report for unfamiliar enquiries.

## Limit the damage
Do not send identity documents to anyone who contacts you first. When a business needs them, use its official portal. If documents were exposed, ask the issuing authority about replacement or a fraud marker.

## Keep evidence
Save screenshots, headers, account numbers and dates. A clear timeline makes disputes and investigations far easier.
""",
        difficulty="intermediate",
        minutes=6,
        signs=(
            "Credit enquiries you did not make",
            "Mail for accounts you never opened",
            "Friends receiving messages you did not send",
            "Requests for your ID documents by message",
        ),
        tips=(
            "Keep a timeline of evidence.",
            "Ask your bank about a fraud marker.",
            "Never send ID documents to unsolicited contacts.",
        ),
        takeaways=(
            "Identity incidents need official reports, not just password resets.",
            "Evidence makes recovery faster.",
        ),
        examples=("A loan opened with a photo of an ID card shared during a fake job application.",),
    ),
]
