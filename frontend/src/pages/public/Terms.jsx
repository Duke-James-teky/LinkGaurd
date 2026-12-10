import { Link } from 'react-router-dom'
import { ScrollText } from 'lucide-react'

const SECTIONS = [
  {
    id: 'agreement',
    title: '1. Agreement',
    body: [
      'These terms are an agreement between you and LinkGuard for the use of this website and application. By creating an account or using the service, you agree to them and acknowledge the Privacy Policy. If you do not agree, do not use the service.',
    ],
  },
  {
    id: 'account',
    title: '2. Your account',
    body: [
      'Give accurate details, keep your password private, and use multi-factor authentication where you can. You are responsible for activity under your account.',
      'One person should use one account. Do not share your session, sell access, or create accounts to avoid limits.',
      'Tell Support at once if you believe someone else has access to your account.',
    ],
  },
  {
    id: 'acceptable-use',
    title: '3. Acceptable use',
    body: [
      'Use LinkGuard to check links and QR codes, learn about security, and manage your own account.',
      'Do not use it to break the law, to attack or probe systems you do not own, to scan internal or private addresses in an attempt to reach them, to send spam, to scrape the service, to overload it, or to resell it without written permission.',
      'Do not upload malware, stolen data, another person’s private information, or content you have no right to share. Support attachments must not contain passwords, card numbers or one-time codes.',
    ],
  },
  {
    id: 'scanning',
    title: '4. What a scan can and cannot tell you',
    body: [
      'LinkGuard runs automated checks and reports the evidence it found. A clean result means no major indicator appeared in the checks that ran. It is not a guarantee that a site, file or message is safe.',
      'Checks can be incomplete when a provider is unavailable, a site blocks automated requests, or an attack is new. The report lists the checks that could not run.',
      'You remain responsible for your security decisions. Do not enter credentials or make payments based only on a scan result.',
    ],
  },
  {
    id: 'assistant',
    title: '5. The AI assistant',
    body: [
      'The assistant explains security topics and LinkGuard features, and explains a scan result. It can be wrong or incomplete. It does not replace the scanning engine, and it cannot change a verdict, a score or your account.',
      'Do not send passwords, one-time codes, card details, private documents or anything you would not share with a third-party provider. The external AI provider is currently disabled. If an eligible provider is enabled later, its processing will be described in the Privacy Policy before activation.',
    ],
  },
  {
    id: 'trial',
    title: '6. Free trial',
    body: [
      'Each new account receives one full-access trial. Its length is set by the server and shown in the interface; it is currently seven days from registration. The trial is granted once per account and does not renew automatically.',
      'When the trial ends, your account continues on the free plan with your records intact. No payment details are required to start the trial.',
    ],
  },
  {
    id: 'paid',
    title: '7. Paid plans and payments',
    body: [
      'Paid plans are shown on the Premium page. Checkout is closed unless it is open in the interface. When it is open, Paystack processes the payment and the price and billing period are shown before you pay.',
      'Payments are handled under Paystack’s terms. LinkGuard does not store your card number. Failed or reversed payments do not grant paid access.',
      'If you believe a payment is wrong, open a support ticket with the transaction reference.',
    ],
  },
  {
    id: 'availability',
    title: '8. Availability and changes',
    body: [
      'LinkGuard is improved over time. Features can change, and a provider can be unavailable for a period. We aim to keep the service working but do not promise uninterrupted availability.',
      'We may update these terms. If a change is material, we ask you to accept the new version and record the version and UTC time of acceptance.',
    ],
  },
  {
    id: 'suspension',
    title: '9. Suspension and termination',
    body: [
      'You can stop using LinkGuard at any time and delete your account from Profile and settings.',
      'We may suspend or close an account that breaks these terms, attacks the service, or puts other users at risk. Where it is safe and lawful to do so, we explain the reason.',
    ],
  },
  {
    id: 'ip',
    title: '10. Intellectual property',
    body: [
      'LinkGuard owns the application, its design, its written lessons and its name. You may use them inside the service. Do not copy, resell or redistribute them without permission.',
      'Videos in lessons belong to their creators and play from YouTube under YouTube’s terms. Links to third-party sites do not transfer any rights.',
    ],
  },
  {
    id: 'liability',
    title: '11. Liability',
    body: [
      'The service is provided as it is. To the extent the law allows, LinkGuard is not liable for indirect or consequential loss, or for a decision you make after a scan or an assistant answer.',
      'Nothing in these terms limits liability that cannot be limited by law, including for fraud or for death or personal injury caused by negligence.',
    ],
  },
  {
    id: 'law',
    title: '12. Governing law and contact',
    body: [
      'These terms are governed by the laws of the Federal Republic of Nigeria, and the courts of Nigeria have jurisdiction.',
      'Questions about these terms: open a support ticket or use the Contact page.',
    ],
  },
]

export default function Terms() {
  return (
    <div>
      <section className="border-b border-line bg-tint">
        <div className="container-page py-12 sm:py-16">
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-accent-700">
            <ScrollText className="h-4 w-4" aria-hidden="true" />
            Legal
          </p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-800 sm:text-4xl">Terms of Service</h1>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-600 sm:text-base">
            The rules for using LinkGuard, what a scan can tell you, and how the trial and paid plans work.
          </p>
          <p className="mt-2 text-xs text-slate-500">Version 2026-12-10 · Last updated 10 December 2026</p>
        </div>
      </section>

      <section className="container-page grid gap-8 py-10 sm:py-14 lg:grid-cols-[220px_minmax(0,1fr)]">
        <nav aria-label="Terms sections" className="hidden lg:block">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">On this page</p>
          <ul className="mt-3 space-y-2 text-sm">
            {SECTIONS.map((section) => (
              <li key={section.id}>
                <a href={`#${section.id}`} className="text-slate-500 hover:text-accent-700">
                  {section.title}
                </a>
              </li>
            ))}
          </ul>
        </nav>

        <div className="max-w-3xl space-y-8">
          {SECTIONS.map((section) => (
            <section key={section.id} id={section.id} className="scroll-mt-24">
              <h2 className="text-lg font-semibold text-slate-800">{section.title}</h2>
              <div className="mt-2 space-y-2.5">
                {section.body.map((paragraph) => (
                  <p key={paragraph} className="text-sm leading-7 text-slate-600">
                    {paragraph}
                  </p>
                ))}
              </div>
            </section>
          ))}

          <section className="rounded-2xl border border-line bg-tint p-5">
            <h2 className="text-base font-semibold text-slate-800">Related documents</h2>
            <div className="mt-2 flex flex-wrap gap-3 text-sm font-medium">
              <Link to="/privacy" className="text-accent-700 hover:text-accent-800">
                Privacy Policy
              </Link>
              <Link to="/contact" className="text-accent-700 hover:text-accent-800">
                Contact &amp; support
              </Link>
            </div>
          </section>
        </div>
      </section>
    </div>
  )
}
