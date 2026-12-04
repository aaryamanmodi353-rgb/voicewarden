import { Activity } from 'lucide-react'
import { GlassPanel } from '@/components/glass/GlassPanel'

export function CalibrationChart() {
  return (
    <GlassPanel title="Judge calibration" description="Reliability diagram and ECE">
      <div className="flex min-h-48 flex-col items-center justify-center rounded-control border border-dashed border-line/20 bg-black/[.06] px-5 text-center">
        <Activity size={19} className="text-muted" />
        <p className="mt-3 text-sm font-medium text-ink">Calibration labels are not exposed</p>
        <p className="mt-1 max-w-sm text-xs leading-5 text-muted">
          The review API only returns open and claimed items. Resolved labels and judge calibration
          data need a backend endpoint.
        </p>
      </div>
    </GlassPanel>
  )
}
