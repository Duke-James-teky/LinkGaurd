import { Link } from 'react-router-dom'
import { ShieldCheck } from 'lucide-react'
import { useConfig, whatsappLink } from '../../context/ConfigContext'

const SECTIONS = [
  {
    id: 'who-we-are',
    title: 'Who operates LinkGuard',
    body: [
      'LinkGuard is a link-checking and online-safety service. It is operated by the LinkGuard team. For any question about this policy or your data, use the Support page or the WhatsApp support option shown on the Contact page.',
    ],
  },
  {
    id: 'what-we-collect',
    title: 'What we collect',
    body: [
      'Account details: your name, email address, a one-way hash of your password, and whether your email address is verified.',
      'Optional profile details you choose to add: country, headline, short bio, security goal and phone number. Phone numbers are used only for optional SMS security alerts when you turn them on.',
      'Scan details: the address you submit, the domain, the result of the checks, findings, timestamps and the risk score. This includes scans you keep in your history.',
      'Learning details: lessons you mark complete, quiz attempts and results, streaks and progress.',
      'Assistant details: the messages you send to the assistant, the recent turns of that conversation, and redacted scan facts when you open the assistant from a scan result.',
      'Support details: the content of tickets you open and any attachment you add.',
      'Technical details: IP address, browser type and time of requests, kept in security and audit logs to protect the service and investigate abuse.',
      'Payment details: when paid plans are open, Paystack processes the payment and LinkGuard keeps the reference, plan and status. LinkGuard does not receive or store your card number.',
    ],
  },
  {
    id: 'why',
    title: 'Why we use it, and our lawful basis',
    body: [
      'To create and run your account, check the links you submit, save your history and learning progress: performance of our contract with you.',
      'To keep the service secure, prevent abuse, fix faults and improve the product: our legitimate interest in running a safe service.',
      'To send optional product email or SMS security alerts: your consent, which you can withdraw at any time in Profile and settings.',
      'To meet accounting, fraud-prevention and legal duties: compliance with a legal obligation.',
      'We process personal data in line with the Nigeria Data Protection Act 2023. This page explains our practice; it is not a claim of certification by any regulator.',
    ],
  },
  {
    id: 'ai',
    title: 'The AI assistant and Google Gemini',
    body: [
      'The assistant is powered by a Google Gemini model. The request goes from the LinkGuard server to Google. Your browser never receives the provider key.',
      'When you use the assistant, LinkGuard sends your message, the recent turns of the same conversation, and, if you opened it from a scan, redacted facts about that scan: domain, score, band, verdict, finding titles, checks that ran, checks that did not run, certificate issuer, domain age and redirect count.',
      'LinkGuard does not send your password, session cookies, payment details, full URL with its query string, or another person’s records to the provider.',
      'Google’s free tier for the Gemini API states that API input and output may be used to improve Google products and may be reviewed by humans. Do not type secrets, passwords, one-time codes or private documents into the assistant.',
      'The assistant cannot change your account, a scan verdict or a score. A scan verdict always comes from the LinkGuard scanning engine.',
    ],
  },
  {
    id: 'sharing',
    title: 'Who we share data with',
    body: [
      'Google (Gemini API) for assistant answers when the assistant is enabled.',
      'Brevo for account email such as verification and password-reset messages, when email delivery is configured.',
      'Cloudinary for the storage of private support attachments, when configured.',
      'Paystack for card and transfer payments, only when paid plans are open.',
      'Our hosting and database provider, which stores the service data.',
      'We do not sell personal data, and we do not share it for advertising. We may disclose data if the law requires it or to investigate abuse.',
    ],
  },
  {
    id: 'transfers',
    title: 'International transfers',
    body: [
      'Some providers process data outside Nigeria, including Google, Brevo, Cloudinary and Paystack. Where that happens, the transfer relies on the provider’s contractual safeguards and the conditions set by the Nigeria Data Protection Act 2023.',
    ],
  },
  {
    id: 'retention',
    title: 'How long we keep data',
    body: [
      'We keep personal data only for as long as it is needed for the purposes above, or as the law requires.',
      'When you delete your account, your profile, scans, tickets, attachments and learning records are removed or anonymised, and your sessions end immediately.',
      'Security audit and payment records are kept in a form that no longer identifies you, so that financial and security records stay complete.',
    ],
  },
  {
    id: 'rights',
    title: 'Your rights',
    body: [
      'Under the Nigeria Data Protection Act 2023 you can ask to see the personal data we hold about you, ask us to correct it, ask us to delete it, object to or restrict certain processing, ask for a copy in a portable format, and withdraw consent where consent is the basis.',
      'Use the Support page to make a request. We may need to confirm your identity first. We answer within the time the law allows.',
      'You can also complain to the Nigeria Data Protection Commission. Please contact us first so we can try to resolve the issue.',
    ],
  },
  {
    id: 'cookies',
    title: 'Cookies and local storage',
    body: [
      'LinkGuard sets essential cookies only: a session cookie, a refresh cookie and a CSRF token cookie. They keep you signed in and protect forms from cross-site request forgery. The service cannot work without them.',
      'LinkGuard always uses its dark theme, so no theme setting is saved in your browser.',
      'LinkGuard does not use advertising cookies or third-party analytics trackers. Embedded YouTube videos load only after you press play, and YouTube then applies its own cookies and policies.',
    ],
  },
  {
    id: 'security',
    title: 'How we protect data',
    body: [
      'Passwords are stored as one-way hashes. Sessions use signed cookies with CSRF protection. Access to another person’s scans or tickets is checked on the server. Provider keys stay on the server and are never sent to the browser.',
      'No service can promise perfect security. Tell Support at once if you think your account has been accessed without your permission.',
    ],
  },
  {
    id: 'changes',
    title: 'Changes to this policy',
    body: [
      'This policy has a version and a date. If a change is material, LinkGuard asks you to accept the new version the next time you use the service, and records the version and UTC time of your acceptance.',
    ],
  },
]

export default function Privacy() {
  const { config } = useConfig()
  const supportHref = whatsappLink(config, 'Hello LinkGuard, I have a privacy question.')

  return (
    <div>
      <section className="border-b border-line bg-tint">
        <div className="container-page py-12 sm:py-16">
          <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-widest text-accent-700">
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
            Legal
          </p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-800 sm:text-4xl">Privacy Policy</h1>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-600 sm:text-base">
            What LinkGuard collects, why it uses it, who it shares it with, and the choices you have.
          </p>
          <p className="mt-2 text-xs text-slate-500">Version 2026-12-09 · Last updated 9 December 2026</p>
        </div>
      </section>

      <section className="container-page grid gap-8 py-10 sm:py-14 lg:grid-cols-[220px_minmax(0,1fr)]">
        <nav aria-label="Policy sections" className="hidden lg:block">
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
            <h2 className="text-base font-semibold text-slate-800">Contact us about privacy</h2>
            <p className="mt-1.5 text-sm leading-7 text-slate-600">
              Open a support ticket from your account, or message LinkGuard Support on WhatsApp. Both routes reach the
              team that handles data requests.
            </p>
            <div className="mt-3 flex flex-wrap gap-3 text-sm font-medium">
              <Link to="/contact" className="text-accent-700 hover:text-accent-800">
                Contact &amp; support
              </Link>
              {supportHref ? (
                <a
                  href={supportHref}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-accent-700 hover:text-accent-800"
                >
                  WhatsApp support
                </a>
              ) : null}
              <Link to="/terms" className="text-accent-700 hover:text-accent-800">
                Terms of Service
              </Link>
            </div>
          </section>
        </div>
      </section>
    </div>
  )
}
