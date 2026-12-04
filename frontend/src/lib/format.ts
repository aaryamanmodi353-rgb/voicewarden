/** Formats numeric values consistently with tabular digits and locale grouping. */
export function formatNumber(value: number, maximumFractionDigits = 0) {
  return new Intl.NumberFormat(undefined, { maximumFractionDigits }).format(value)
}

export function formatPercent(value: number, fractionDigits = 1) {
  return new Intl.NumberFormat(undefined, {
    style: 'percent',
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  }).format(value)
}

export function formatDuration(milliseconds: number) {
  if (milliseconds < 1000) return `${formatNumber(milliseconds, 1)} ms`
  return `${formatNumber(milliseconds / 1000, 2)} s`
}

export function formatBytes(bytes: number) {
  if (bytes < 1024) return `${formatNumber(bytes)} B`
  const units = ['KB', 'MB', 'GB', 'TB']
  let value = bytes / 1024
  let index = 0
  while (value >= 1024 && index < units.length - 1) {
    value /= 1024
    index += 1
  }
  return `${formatNumber(value, 1)} ${units[index]}`
}
