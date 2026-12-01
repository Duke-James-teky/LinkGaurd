import { Link } from 'react-router-dom'
import { ArrowRight, BookOpen, Lock, MessageCircle, ShieldCheck, UserCheck } from 'lucide-react'
import { Button, Card } from '../../components/ui'
import { useConfig, whatsappLink } from '../../context/ConfigContext'

const PRINCIPLES = [
  {
    icon: ShieldCheck,
    title: 'Evidence over alarm',
    body: 'Every finding names the check that produced it and what it observed. We do not invent threats, testimonials or statistics to look more impressive.',
  },
  {
    icon: Lock,
    title: 'Privacy by default',
    body: 'Anonymous scans are not stored. Signed-in scans belong to your account, are never sold, and you can delete one scan or your whole history at any time.',
  },
  {
    icon: UserCheck,
    title: 'Humans verify payments',
    body: 'Premium is billed by manual transfer. An administrator reviews each submitted reference before anything is activated — never automatically.',
  },
]

export default function About() {
  const { config } = useConfig()
  const supportHref = whatsappLink(config, 'Hello LinkGuard, I have a question about the platform.')

  return (
    <div>
      <section className="bg-navy-900">
        <div className="container-page py-14 sm:py-20">
          <p className="text-xs font-semibold uppercase tracking-widest text-accent-300">About LinkGuard</p>
          <h1 className="mt-2 max-w-3xl text-3xl font-semibold tracking-tight text-white sm:text-4xl">
            A calmer way to decide whether a link deserves a click
          </h1>
          <p className="mt-4 max-w-2xl text-sm leading-7 text-slate-300 sm:text-base">
            Most people are asked to judge a link in seconds, often on a phone, often while distracted. LinkGuard
            exists to make that decision clearer: inspect the link, explain what was found, and teach the pattern so
            the next one is easier.
          </p>
        </div>
      </section>

      <section className="container-page py-12 sm:py-16">
        <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr]">
          <div>
            <h2 className="text-xl font-semibold text-slate-800 sm:text-2xl">What LinkGuard is</h2>
            <div className="mt-3 space-y-3 text-sm leading-7 text-slate-700">
              <p>
                LinkGuard is a link and QR inspection workspace with an education layer. You can scan a destination,
                see the domain and redirect context behind it, read the specific indicators that affected the score,
                and keep a private history of what you checked.
              </p>
              <p>
                The Learn Center covers phishing, social engineering, passwords, safe browsing and response steps.
                Quizzes use a reviewed question bank, and Threat Watch publishes advisories with their sources and
                precautions.
              </p>
              <p>
                The platform is designed for everyday users rather than security teams. It avoids jargon where plain
                language works, and it never tells you that a website is guaranteed safe.
              </p>
            </div>

            <h2 className="mt-8 text-xl font-semibold text-slate-800 sm:text-2xl">What LinkGuard is not</h2>
            <ul className="mt-3 space-y-2 text-sm leading-7 text-slate-700">
              <li className="flex gap-2">
                <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-accent-500" aria-hidden="true" />
                Not a guarantee. A low score means the checks that ran did not find major indicators at that moment.
              </li>
              <li className="flex gap-2">
                <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-accent-500" aria-hidden="true" />
                Not a browser extension or antivirus. It does not monitor everything you open.
              </li>
              <li className="flex gap-2">
                <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-accent-500" aria-hidden="true" />
                Not a place to enter credentials. LinkGuard never asks for your password, OTP or card details.
              </li>
            </ul>
          </div>

          <div className="space-y-4">
            {PRINCIPLES.map((principle) => {
              const Icon = principle.icon
              return (
                <Card key={principle.title}>
                  <span className="inline-flex h-9 w-9 items-center justify-center rounded-lg bg-accent-50 text-accent-700">
                    <Icon className="h-4 w-4" aria-hidden="true" />
                  </span>
                  <h3 className="mt-2.5 text-sm font-semibold text-slate-800">{principle.title}</h3>
                  <p className="mt-1 text-sm leading-6 text-slate-600">{principle.body}</p>
                </Card>
              )
            })}
          </div>
        </div>

        <div className="mt-10 rounded-2xl border border-edge bg-white/[0.045] p-6">
          <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-800">Questions, corrections or a partnership?</h2>
              <p className="mt-1 text-sm text-slate-600">
                Support runs over WhatsApp. Signed-in users can also open a tracked support ticket.
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              {supportHref ? (
                <Button as="a" href={supportHref} target="_blank" rel="noopener noreferrer" size="sm">
                  <MessageCircle className="h-4 w-4" aria-hidden="true" />
                  WhatsApp support
                </Button>
              ) : null}
              <Button as={Link} to="/contact" variant="secondary" size="sm">
                Contact page
              </Button>
            </div>
          </div>
        </div>

        <div className="mt-8 grid gap-4 sm:grid-cols-2">
          <Link
            to="/education"
            className="group flex items-start gap-3 rounded-2xl border border-edge bg-white/[0.045] p-5 hover:border-accent-300"
          >
            <BookOpen className="mt-0.5 h-5 w-5 text-accent-700" aria-hidden="true" />
            <span>
              <span className="block text-sm font-semibold text-slate-800">Browse the Learn Center</span>
              <span className="mt-1 block text-sm text-slate-600">
                Read a lesson without creating an account.
              </span>
            </span>
            <ArrowRight className="ml-auto mt-1 h-4 w-4 shrink-0 text-slate-400 group-hover:text-accent-700" />
          </Link>
          <Link
            to="/how-it-works"
            className="group flex items-start gap-3 rounded-2xl border border-edge bg-white/[0.045] p-5 hover:border-accent-300"
          >
            <ShieldCheck className="mt-0.5 h-5 w-5 text-accent-700" aria-hidden="true" />
            <span>
              <span className="block text-sm font-semibold text-slate-800">See how scanning works</span>
              <span className="mt-1 block text-sm text-slate-600">
                The checks, the scoring bands and the limits.
              </span>
            </span>
            <ArrowRight className="ml-auto mt-1 h-4 w-4 shrink-0 text-slate-400 group-hover:text-accent-700" />
          </Link>
        </div>
      </section>
    </div>
  )
}
