import type { FC, MouseEvent } from 'react'

type DownloadWidget = {
  label?: string
  fileName?: string
  filename?: string
  mimeType?: string
  mime_type?: string
}

type DownloadButtonProps = {
  data: any
  widget?: DownloadWidget
  compact?: boolean
}

function escapeCsvValue(value: any) {
  if (value === null || value === undefined)
    return ''
  const text = typeof value === 'object' ? JSON.stringify(value) : String(value)
  return /[",\n\r]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
}

function toCsv(rows: any[]) {
  if (!rows.length)
    return ''
  const headers = Array.from(rows.reduce((set, row) => {
    if (row && typeof row === 'object' && !Array.isArray(row)) {
      Object.keys(row).forEach(key => set.add(key))
    }
    return set
  }, new Set<string>()))

  if (!headers.length)
    return rows.map(escapeCsvValue).join('\n')

  return [
    headers.map(escapeCsvValue).join(','),
    ...rows.map(row => headers.map(header => escapeCsvValue(row?.[header])).join(',')),
  ].join('\n')
}

function serializeDownload(data: any, mimeType: string) {
  if (typeof data === 'string')
    return data

  if (mimeType === 'text/csv' && Array.isArray(data))
    return toCsv(data)

  if (mimeType === 'application/json')
    return JSON.stringify(data, null, 2)

  if (Array.isArray(data))
    return toCsv(data)

  if (data && typeof data === 'object')
    return JSON.stringify(data, null, 2)

  return String(data ?? '')
}

const DownloadButton: FC<DownloadButtonProps> = ({ data, widget, compact = false }) => {
  const label = widget?.label || '下载'
  const fileName = widget?.fileName || widget?.filename || 'download.csv'
  const mimeType = widget?.mimeType || widget?.mime_type || 'text/csv'

  const handleDownload = (event: MouseEvent<HTMLButtonElement>) => {
    event.preventDefault()
    event.stopPropagation()

    const content = serializeDownload(data, mimeType)
    const blob = new Blob([content], { type: `${mimeType};charset=utf-8` })
    const url = URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = fileName
    document.body.appendChild(link)
    link.click()
    link.remove()
    URL.revokeObjectURL(url)
  }

  return (
    <button
      type="button"
      onClick={handleDownload}
      onMouseDown={event => event.stopPropagation()}
      className={compact
        ? 'rounded border border-emerald-200 bg-emerald-50 px-2 py-1 text-[0.55rem] font-semibold text-emerald-700'
        : 'rounded-md border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs font-semibold text-emerald-700 hover:bg-emerald-100'}
    >
      {label}
    </button>
  )
}

export default DownloadButton
