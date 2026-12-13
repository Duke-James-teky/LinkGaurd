import { Link } from 'react-router-dom'
import { BookOpen, MessageCircle, ShieldAlert, MessageSquare, ArrowRight } from 'lucide-react'
import { Button, Card } from '../../components/ui'
import { useConfig, whatsappLink } from '../../context/ConfigContext'

export default function Contact() {
  const { config } = useConfig()
  const supportHref = whatsappLink(
    config,
    'Hello LinkGuard, I need help.\n\nWhat I was doing:\nWhat happened:\nThe link or scan involved (if any):',
  )

  return (
    <div>
      <section className="border-b border-line bg-tint">
        <div className="container-page py-12 sm:py-16">
          <p className="text-xs font-semibold uppercase tracking-widest text-accent-300">Contact & support</p>
          <h1 className="mt-2 text-3xl font-semibold tracking-tight text-slate-100 sm:text-4xl">
            Get help without guessing
          </h1>
          <p className="mt-3 max-w-2xl text-sm leading-7 text-slate-300 sm:text-base">
            Support is handled over WhatsApp. If you are signed in, you can also open a tracked support ticket that
            keeps the whole conversation in one place.
          </p>
        </div>
      </section>

      <section className="container-page py-10 sm:py-14">
        <div className="grid gap-4 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <div className="flex items-start gap-4">
              <span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-emerald-50 text-emerald-700">
                <MessageCircle className="h-5 w-5" aria-hidden="true" />
              </span>
              <div className="min-w-0">
                <h2 className="text-lg font-semibold text-slate-100">WhatsApp support</h2>
                <p className="mt-1 text-sm leading-6 text-slate-300">
                  The fastest route for account questions, payment verification follow-ups and reporting a wrong scan
                  result.
                </p>
                {supportHref ? (
                  <Button
                    as="a"
                    href={supportHref}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="mt-4"
                    size="sm"
                  >
                    <MessageCircle className="h-4 w-4" aria-hidden="true" />
                    Chat with LinkGuard Support
                  </Button>
                ) : (
                  <p className="mt-3 text-sm text-slate-500">
                    The support number is unavailable right now. Please try again later.
                  </p>
                )}
                {config.whatsapp_number ? (
                  <p className="mt-3 font-mono text-sm text-slate-200">{config.whatsapp_number}</p>
                ) : null}
                <p className="mt-3 text-xs leading-5 text-slate-500">
                  LinkGuard support will never ask for your password, card number, bank PIN or OTP.
                </p>
              </div>
            </div>
          </Card>

          <Card>
            <span className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-accent-400/[0.08] text-accent-300">
              <MessageSquare className="h-4 w-4" aria-hidden="true" />
            </span>
            <h2 className="mt-2.5 text-sm font-semibold text-slate-100">Tracked support ticket</h2>
            <p className="mt-1 text-sm leading-6 text-slate-300">
              Signed-in users can report a bug, request a feature, flag a false positive or ask about billing. Every
              ticket has a reference and a reply thread.
            </p>
            <div className="mt-4 flex flex-col gap-2">
              <Button as={Link} to="/app/profile/support" size="sm" variant="secondary">
                Open a support ticket
              </Button>
              <Button as={Link} to="/signin" size="sm" variant="ghost">
                Sign in first
              </Button>
            </div>
          </Card>
        </div>

        <div className="mt-6 grid gap-4 sm:grid-cols-2">
          <Card>
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <ShieldAlert className="h-4 w-4 text-amber-300" aria-hidden="true" />
              Reporting a wrong result
            </h2>
            <p className="mt-2 text-sm leading-6 text-slate-300">
              Include the exact link, what the scan reported and why you believe it is wrong. If you still have the
              scan saved, open it and use the feedback form so the report is attached to the scan automatically.
            </p>
            <Link
              to="/app/history"
              className="mt-3 inline-flex items-center gap-1 text-sm font-medium text-accent-300 hover:text-accent-200"
            >
              Go to scan history
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </Card>
          <Card>
            <h2 className="flex items-center gap-2 text-sm font-semibold text-slate-100">
              <BookOpen className="h-4 w-4 text-accent-300" aria-hidden="true" />
              Before you message
            </h2>
            <ul className="mt-2 space-y-1.5 text-sm leading-6 text-slate-300">
              <li>Check the Learn Center — the answer may already be covered.</li>
              <li>For payment questions, keep your transaction reference ready.</li>
              <li>Never send a screenshot containing your full card number or password.</li>
            </ul>
            <Link
              to="/education"
              className="mt-3 inline-flex items-center gap-1 text-sm font-medium text-accent-300 hover:text-accent-200"
            >
              Browse lessons
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </Card>
        </div>
      </section>
    </div>
  )
}
