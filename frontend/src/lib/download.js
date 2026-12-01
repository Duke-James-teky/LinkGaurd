import { api } from './api'

export async function downloadScanReport(scanId, filename) {
  const response = await api.raw(`/scans/${scanId}/report.pdf`)
  const blob = await response.blob()
  const url = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename || `linkguard-report-${scanId}.pdf`
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.setTimeout(() => URL.revokeObjectURL(url), 3000)
}
