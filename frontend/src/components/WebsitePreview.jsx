import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Globe2, Link2, Loader2, ShieldAlert } from 'lucide-react'
import { api } from '../lib/api'
import { Alert, Badge, Button, Modal } from './ui'
import { formatDateTime } from '../lib/format'

function Section({ title, children }) {
  return (
    <section className="border-t border-line pt-4 first:border-0 first:pt-0">
      <h3 className="text-xs font-semibold uppercase tracking-[0.12em] text-slate-500">{title}</h3>
      <div className="mt-2 text-sm leading-6 text-slate-300">{children}</div>
    </section>
  )
}

export default function WebsitePreview({ scan }) {
  const [open, setOpen] = useState(false)
  const { data, isLoading, isError, error } = useQuery({
    queryKey: ['scan-preview', scan.id],
    queryFn: () => api.get(`/scans/${scan.id}/preview`),
    enabled: open,
    retry: false,
  })

  return (
    <>
      <Button size="sm" variant="secondary" onClick={() => setOpen(true)}>
        <Globe2 className="h-4 w-4" aria-hidden="true" />
        View website preview
      </Button>

      <Modal
        open={open}
        onClose={() => setOpen(false)}
        title="Website preview"
        description={`Captured content for ${scan.domain}. LinkGuard did not open the site in your browser.`}
        footer={
          <Button variant="secondary" onClick={() => setOpen(false)}>
            Close preview
          </Button>
        }
      >
        <div className="max-h-[65vh] space-y-4 overflow-y-auto pr-1">
          <p className="flex items-start gap-2 rounded-lg border border-amber-400/25 bg-amber-500/[0.07] p-2.5 text-xs leading-5 text-amber-200">
            <ShieldAlert className="mt-0.5 h-3.5 w-3.5 shrink-0" aria-hidden="true" />
            This text comes from a third-party page and is shown as plain text. LinkGuard does not run its
            scripts, load its images or follow its links here. The scanner verdict above stays authoritative.
          </p>

          {isLoading ? (
            <p className="flex items-center gap-2 text-sm text-slate-400" role="status">
              <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />
              Loading the saved capture…
            </p>
          ) : null}

          {isError ? <Alert tone="danger">{error?.message || 'The preview could not be loaded.'}</Alert> : null}

          {data && !data.available ? (
            <Alert tone="warning" title="No page content is available">
              {data.reason}
            </Alert>
          ) : null}

          {data?.available ? (
            <>
              <div className="flex flex-wrap items-center gap-2">
                <Badge tone="neutral">HTTP {data.http_status || 'unknown'}</Badge>
                <Badge tone={data.inaccessible ? 'warning' : 'success'}>
                  {data.inaccessible ? 'Limited or blocked page' : 'Content retrieved'}
                </Badge>
                <span className="text-xs text-slate-500">
                  Captured {data.retrieved_at ? formatDateTime(data.retrieved_at) : 'at scan time'}
                </span>
              </div>

              <Section title="Page identity">
                <p className="text-base font-semibold text-slate-800">{data.title || 'No page title'}</p>
                {data.description ? <p className="mt-1 text-slate-400">{data.description}</p> : null}
                <p className="mt-2 break-all font-mono text-xs text-slate-500">{data.final_url}</p>
                {data.language ? <p className="mt-1 text-xs text-slate-500">Language: {data.language}</p> : null}
              </Section>

              {data.observations?.length ? (
                <Section title="What the content shows">
                  <ul className="list-disc space-y-1 pl-5">
                    {data.observations.map((item, index) => (
                      <li key={index}>{item}</li>
                    ))}
                  </ul>
                </Section>
              ) : null}

              {data.headings?.length ? (
                <Section title="Headings">
                  <ul className="space-y-1">
                    {data.headings.map((heading, index) => (
                      <li
                        key={index}
                        className={
                          heading.level === 1
                            ? 'text-base font-semibold text-slate-800'
                            : heading.level === 2
                              ? 'font-medium text-slate-300'
                              : 'text-slate-400'
                        }
                      >
                        {heading.text}
                      </li>
                    ))}
                  </ul>
                </Section>
              ) : null}

              {data.text ? (
                <Section title="Visible text">
                  <p className="max-h-56 overflow-y-auto whitespace-pre-wrap break-words rounded-lg border border-line bg-tint-weak p-3 text-sm text-slate-300">
                    {data.text}
                  </p>
                </Section>
              ) : null}

              {data.forms?.length ? (
                <Section title={`Forms (${data.forms.length})`}>
                  <ul className="space-y-2">
                    {data.forms.map((form, index) => (
                      <li key={index} className="rounded-lg border border-line bg-tint-weak p-2.5 text-xs">
                        <p className="font-medium text-slate-200">
                          {form.method?.toUpperCase()} {form.action || '(same page)'}
                        </p>
                        <p className="mt-1 text-slate-500">
                          {form.has_password ? 'Asks for a password. ' : 'No password field. '}
                          {form.external_action ? 'Sends data to another domain.' : 'Submits to this domain.'}
                        </p>
                      </li>
                    ))}
                  </ul>
                  <p className="mt-2 text-xs text-slate-500">LinkGuard did not submit any form.</p>
                </Section>
              ) : null}

              {data.links?.length ? (
                <Section title={`Links found (${data.links.length})`}>
                  <p className="mb-2 flex items-center gap-1.5 text-xs text-slate-500">
                    <Link2 className="h-3.5 w-3.5" aria-hidden="true" />
                    Shown as text only. LinkGuard does not open these addresses from the preview.
                  </p>
                  <ul className="max-h-48 space-y-1 overflow-y-auto font-mono text-xs">
                    {data.links.map((link, index) => (
                      <li key={index} className="break-all text-slate-400">
                        {link.text ? <span className="text-slate-300">{link.text} — </span> : null}
                        {link.url}
                      </li>
                    ))}
                  </ul>
                </Section>
              ) : null}

              {data.resource_domains?.length ? (
                <Section title="Other domains loaded by the page">
                  <div className="flex flex-wrap gap-1.5">
                    {data.resource_domains.map((domain) => (
                      <Badge key={domain} tone="neutral">
                        {domain}
                      </Badge>
                    ))}
                  </div>
                </Section>
              ) : null}

              {data.limitations?.length ? (
                <Section title="Extraction limits">
                  <ul className="list-disc space-y-1 pl-5 text-xs text-slate-500">
                    {data.limitations.map((item, index) => (
                      <li key={index}>{typeof item === 'string' ? item : JSON.stringify(item)}</li>
                    ))}
                  </ul>
                </Section>
              ) : null}

              <p className="text-xs leading-5 text-slate-500">
                Only publicly served content is shown. A login wall, bot block or script-only page can hide
                most of a site; that is a limit of retrieval, not a safety result.
              </p>
            </>
          ) : null}
        </div>
      </Modal>
    </>
  )
}
