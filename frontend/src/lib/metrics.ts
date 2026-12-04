export type MetricSample = { name: string; value: number; labels: Record<string, string> }

export function parsePrometheus(text: string): MetricSample[] {
  return text.split(/\r?\n/).flatMap((line) => {
    if (!line || line.startsWith('#')) return []
    const match =
      /^([a-zA-Z_:][a-zA-Z0-9_:]*)(?:\{([^}]*)\})?\s+(-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?)$/.exec(line)
    if (!match) return []
    const labels = Object.fromEntries(
      [...(match[2] ?? '').matchAll(/([a-zA-Z_][\w]*)="((?:\\.|[^"])*)"/g)].map((item) => [
        item[1],
        item[2],
      ]),
    )
    return [{ name: match[1], value: Number(match[3]), labels }]
  })
}

export function quantile(values: number[], fraction: number) {
  if (!values.length) return null
  const sorted = [...values].sort((a, b) => a - b)
  return sorted[Math.min(sorted.length - 1, Math.ceil(fraction * sorted.length) - 1)]
}

export function latencySamples(samples: MetricSample[]) {
  return samples
    .filter((sample) => sample.name === 'yubiverify_audit_latency_ms_value')
    .map((sample) => sample.value)
}
