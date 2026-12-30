import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'

export interface DistributionSlice {
  name: 'Safe' | 'Suspicious' | 'High Risk'
  count: number
  percentage: number
  colorVar: string
}

interface RiskDonutChartProps {
  data: DistributionSlice[]
  atRiskPercent: number
  totalCount: number
}

export function RiskDonutChart({
  data,
  atRiskPercent,
  totalCount,
}: RiskDonutChartProps) {
  return (
    <div className="rounded-[var(--radius-panel)] border border-border-subtle bg-bg-card p-4 sm:p-5 shadow-[var(--shadow-panel)]">
      <div className="flex items-center justify-between gap-2">
        <div>
          <h2 className="text-sm font-bold text-text-primary sm:text-base">
            Risk Distribution
          </h2>
          <p className="text-xs text-text-secondary">
            Calculated from {totalCount} demo mandates
          </p>
        </div>
        <span className="rounded-lg border border-border-subtle bg-bg-secondary px-2 py-0.5 text-[11px] font-semibold text-text-secondary">
          DEMO DATA
        </span>
      </div>

      <div className="mt-3 grid grid-cols-1 items-center gap-3 sm:grid-cols-[156px_1fr]">
        <div className="relative mx-auto h-36 w-36">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={data}
                dataKey="count"
                nameKey="name"
                innerRadius={44}
                outerRadius={66}
                paddingAngle={2}
                stroke="none"
              >
                {data.map((entry) => (
                  <Cell key={entry.name} fill={entry.colorVar} />
                ))}
              </Pie>
              <Tooltip
                formatter={(value, name) => [`${value} mandates`, String(name)]}
                contentStyle={{
                  backgroundColor: 'var(--color-bg-elevated)',
                  borderColor: 'var(--color-border-subtle)',
                  borderRadius: '10px',
                  color: 'var(--color-text-primary)',
                  fontSize: '12px',
                }}
                itemStyle={{ color: 'var(--color-text-primary)' }}
              />
            </PieChart>
          </ResponsiveContainer>

          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center text-center">
            <span className="text-xl font-bold text-text-primary tabular-nums">
              {atRiskPercent}%
            </span>
            <span className="text-[11px] font-medium text-text-secondary">
              At Risk
            </span>
          </div>
        </div>

        <ul className="space-y-2">
          {data.map((item) => (
            <li
              key={item.name}
              className="flex items-center justify-between gap-3 rounded-xl border border-border-subtle bg-bg-secondary/60 px-3 py-2"
            >
              <div className="flex items-center gap-2">
                <span
                  aria-hidden="true"
                  className="h-2.5 w-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: item.colorVar }}
                />
                <span className="text-xs font-medium text-text-primary sm:text-sm">
                  {item.name}
                </span>
              </div>
              <div className="text-right">
                <span className="text-xs font-bold text-text-primary tabular-nums sm:text-sm">
                  {item.percentage}%
                </span>
                <span className="ml-1 text-xs text-text-secondary tabular-nums">
                  ({item.count})
                </span>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  )
}
