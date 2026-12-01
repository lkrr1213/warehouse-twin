import { useEffect, useRef } from "react";

import type { Metrics } from "../types";

interface Props {
  metrics: Metrics;
}

interface TrendProps {
  value: number;
  suffix?: string;
  positiveIsGood?: boolean;
}

function Trend({ value, suffix = "", positiveIsGood = true }: TrendProps) {
  const direction = value > 0 ? "up" : value < 0 ? "down" : "flat";
  const tone = value === 0 ? "flat" : (value > 0) === positiveIsGood ? "good" : "bad";
  const icon = value > 0 ? "↑" : value < 0 ? "↓" : "—";
  return (
    <span className={`metric-trend trend-${direction} trend-${tone}`}>
      {icon} {value === 0 ? "较上一 Tick 持平" : `${Math.abs(value).toFixed(suffix ? 1 : 0)}${suffix}`}
    </span>
  );
}

export function MetricsPanel({ metrics }: Props) {
  const previousRef = useRef(metrics);
  const previous = previousRef.current;

  useEffect(() => {
    previousRef.current = metrics;
  }, [metrics]);

  const completedDelta = metrics.completed_orders - previous.completed_orders;
  const averageDelta = metrics.average_completion_ticks - previous.average_completion_ticks;
  const utilization = Math.min(100, Math.max(0, metrics.utilization * 100));

  return (
    <section className="metrics-overview" aria-label="实时运行指标">
      <div className="core-metrics-grid">
        <article className="core-metric">
          <span>活跃订单</span>
          <strong>{metrics.active_orders}</strong>
          <small>{metrics.active_orders > 0 ? "正在协同执行" : "当前无执行任务"}</small>
        </article>
        <article className="core-metric">
          <span>已完成订单</span>
          <strong>{metrics.completed_orders}</strong>
          <Trend value={completedDelta} />
        </article>
        <article className="core-metric">
          <span>平均完成 Tick</span>
          <strong>{metrics.average_completion_ticks.toFixed(1)}</strong>
          <Trend value={averageDelta} suffix=" Tick" positiveIsGood={false} />
        </article>
        <article className={`core-metric conflict-metric${metrics.conflict_count > 0 ? " has-conflict" : ""}`}>
          <span>冲突次数</span>
          <strong>{metrics.conflict_count}</strong>
          <small>{metrics.conflict_count > 0 ? "已由调度器安全裁决" : "当前运行平稳"}</small>
        </article>
      </div>

      <div className="secondary-metrics">
        <div className="utilization-block">
          <div className="utilization-heading">
            <span>机器人利用率</span>
            <strong>{utilization.toFixed(1)}%</strong>
          </div>
          <div className="utilization-track" aria-label={`机器人利用率 ${utilization.toFixed(1)}%`}>
            <span style={{ width: `${utilization}%` }} />
          </div>
        </div>
        <div className="runtime-stats" aria-label="运行统计">
          <span className="runtime-title">运行统计</span>
          <div><small>总移动距离</small><strong>{metrics.total_distance} 格</strong></div>
          <div><small>等待订单</small><strong>{metrics.waiting_orders}</strong></div>
          <div><small>订单总数</small><strong>{metrics.total_orders}</strong></div>
        </div>
      </div>
    </section>
  );
}
