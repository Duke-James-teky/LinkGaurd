"""Learn Center articles, part 4."""
from __future__ import annotations

from app.db.seed_helpers import article

ARTICLES_4 = [
    article(
        "public-wifi",
        "Public Wi-Fi: what actually protects you",
        "HTTPS still matters on shared networks, but the bigger risks are fake hotspots and careless logins.",
        """
## Realistic risks
Most traffic is encrypted today, so passive eavesdropping is less common than it once was. The bigger risks are rogue hotspots with familiar names, captive portals that harvest credentials, and device settings that expose shared folders.

## Practical rules
Prefer your mobile hotspot for banking and email. Confirm the network name with staff rather than trusting a familiar SSID. Turn off file sharing and AirDrop-style discovery in public. Keep your operating system and browser updated.

## Captive portals
A portal asking for an email address is normal; one asking for your bank password or a payment to "activate" Wi-Fi is not. Close it and use a different network.

## After connecting
Use HTTPS everywhere, avoid installing anything a portal suggests, and sign out of sensitive sessions when you leave. Turn off auto-join for open networks.
""",
        difficulty="beginner",
        minutes=5,
        signs=(
            "Two networks with almost the same name",
            "Portal asking for banking credentials",
            "Requests to install a certificate or app",
            "Open file sharing enabled",
        ),
        tips=(
            "Use a hotspot for banking.",
            "Confirm the SSID with staff.",
            "Disable auto-join for open networks.",
        ),
        takeaways=(
            "Rogue hotspots impersonate familiar names.",
            "HTTPS remains essential on shared networks.",
        ),
        examples=("A free airport Wi-Fi clone collecting email passwords through a fake portal.",),
    ),
    article(
        "scam-messages",
        "Scam messages: SMS, WhatsApp and chat apps",
        "Messaging apps mix trusted contacts with unknown senders. Read the pattern, not the profile photo.",
        """
## Common formats
Fake delivery notices, unpaid tolls, bank alerts, job offers, prize wins, and "wrong number" conversations that slowly build rapport. Some messages contain only a link; others ask you to reply with a code.

## What to inspect
The full phone number or sender ID, the domain behind any link, and whether the message matches something you actually did. A message that could apply to anyone is a mass campaign.

## Do not reply
Replying confirms your number is active and increases future targeting. Report and delete. For known brands, use the in-app reporting flow.

## If you clicked
Do not enter data. If you did, change the password, check active sessions, and tell your bank when payment details were involved.
""",
        difficulty="beginner",
        minutes=4,
        signs=(
            "Message that could apply to anyone",
            "Link to an unusual domain",
            "Request to reply with a code",
            "Wrong-number conversation turning personal",
        ),
        tips=(
            "Never reply to confirm your number.",
            "Report and block instead of engaging.",
            "Verify through the organisation's app.",
        ),
        takeaways=(
            "Engagement increases targeting.",
            "Mass messages rely on volume, not accuracy.",
        ),
        examples=("An unpaid-toll text with a look-alike payment portal.",),
    ),
    article(
        "malware",
        "Malware: how malicious software arrives",
        "Most malware is installed by something you run, not by magic.",
        """
## Delivery routes
Malicious attachments, cracked software, fake updates, browser extensions, sideloaded mobile apps and USB drives. Some campaigns use remote-access tools the victim installs themselves during a fake support call.

## Ransomware
Ransomware encrypts files and demands payment. The only reliable recovery is a backup that the attacker cannot reach. Keep at least one copy offline or versioned, and test restores.

## Signs of infection
Unexpected antivirus alerts, new browser toolbars, redirected searches, unknown apps, sudden slowdowns, or files that will not open. One symptom can be benign; several together warrant investigation.

## Response
Disconnect from the network, do not pay, run a reputable scanner from a clean source, and change passwords from a different device. Report to your provider and, for business impact, your security team.
""",
        difficulty="intermediate",
        minutes=6,
        signs=(
            "Cracked software or key generators",
            "Fake update prompts inside a browser",
            "New extensions or toolbars",
            "Files renamed or failing to open",
        ),
        tips=(
            "Install software only from official sources.",
            "Keep offline backups and test restores.",
            "Disconnect an infected device before cleaning.",
        ),
        takeaways=(
            "Backups beat ransom payments.",
            "Fake updates are a common infection route.",
        ),
        examples=("A 'PDF viewer update' that installs an information stealer.",),
    ),
    article(
        "delivery-scams",
        "Delivery scams: parcels that do not exist",
        "Fake courier messages exploit the one thing everyone expects: a package.",
        """
## The script
A text says a parcel is held, an address is incomplete, or customs fees are due. The link opens a courier-styled page asking for a small payment and then for card details, a PIN or a one-time code.

## Verification
Track parcels only through the courier's official app or website using a reference from your order confirmation. Genuine couriers do not ask for card PINs, banking passwords or codes to release a parcel.

## If you paid
Contact your bank immediately, report the transaction, and change any credentials entered. Keep the message and screenshots.

## Reduce future risk
Use a separate email address for shopping, avoid saving cards on unfamiliar stores, and be sceptical of messages sent outside normal delivery hours.
""",
        difficulty="beginner",
        minutes=4,
        signs=(
            "Delivery fee requested by link",
            "Courier domain differs from the official one",
            "Request for card PIN or code",
            "No matching order in your account",
        ),
        tips=(
            "Track parcels in the courier's official app.",
            "Never pay a release fee through a message link.",
            "Report the message to the courier.",
        ),
        takeaways=(
            "Small fees are bait for card details.",
            "Verify with an order reference, not a link.",
        ),
        examples=("A 'customs fee' page asking for card details and an SMS code.",),
    ),
    article(
        "online-impersonation",
        "Online impersonation: fake profiles and cloned accounts",
        "Impersonation borrows someone's credibility to reach their contacts and customers.",
        """
## Forms it takes
Cloned social profiles, fake support accounts, look-alike business pages, and email display-name spoofing. Attackers may copy photos, bios and even recent posts to appear genuine.

## How to verify
Check the account handle, creation date and posting history. Contact the person through a channel you already had. For businesses, confirm the domain and use the support channel on the official website.

## If you are impersonated
Report the profile to the platform, tell your contacts through another channel, and publish a short notice on your official page. Enable MFA and check for unauthorized password resets.

## Do not engage
Arguing with an impersonator gives them attention and information. Report, block, and preserve evidence.
""",
        difficulty="beginner",
        minutes=4,
        signs=(
            "Handle differs by a character",
            "New account with copied photos",
            "Urgent request from a 'friend'",
            "Support account in DMs asking for login details",
        ),
        tips=(
            "Verify handles, not display names.",
            "Contact the person via a known number.",
            "Report impersonation with screenshots.",
        ),
        takeaways=(
            "Identity on social platforms is easy to copy.",
            "Out-of-band verification settles it.",
        ),
        examples=("A fake 'LinkGuard Support' account messaging users for their login codes.",),
    ),
]
