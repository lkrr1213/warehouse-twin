import { useState } from "react";

import type { PointSelectionMode, WarehouseMapData } from "../types";

interface Props {
  map: WarehouseMapData;
  pickup: string;
  dropoff: string;
  selectionMode: PointSelectionMode;
  onPickupChange: (code: string) => void;
  onDropoffChange: (code: string) => void;
  onSelectionModeChange: (mode: PointSelectionMode) => void;
  onCreate: (pickupCode: string, dropoffCode: string, priority: number) => Promise<void>;
}

export function OrderForm({
  map,
  pickup,
  dropoff,
  selectionMode,
  onPickupChange,
  onDropoffChange,
  onSelectionModeChange,
  onCreate,
}: Props) {
  const [priority, setPriority] = useState(3);
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setSubmitting(true);
    try {
      await onCreate(pickup, dropoff, priority);
    } finally {
      setSubmitting(false);
    }
  };

  const pointLabel = (code: string, points: Record<string, { x: number; y: number }>) => {
    const point = points[code];
    return `${code}  (${point.x}, ${point.y})`;
  };

  return (
    <section className="order-form-panel" id="order-form">
      <div className="section-heading compact">
        <div>
          <span className="eyebrow">新建任务</span>
          <h2>创建搬运订单</h2>
        </div>
        <span className="order-symbol">＋</span>
      </div>
      <form onSubmit={(event) => void submit(event)}>
        <div className="point-mode-switch" role="group" aria-label="地图选点模式">
          <button
            type="button"
            className={selectionMode === "pickup" ? "active" : ""}
            onClick={() => onSelectionModeChange("pickup")}
          >
            取货点
          </button>
          <button
            type="button"
            className={selectionMode === "dropoff" ? "active" : ""}
            onClick={() => onSelectionModeChange("dropoff")}
          >
            卸货点
          </button>
        </div>
        <div className="form-row">
          <label>
            <span>取货点</span>
            <select
              value={pickup}
              onFocus={() => onSelectionModeChange("pickup")}
              onChange={(event) => onPickupChange(event.target.value)}
            >
              {Object.keys(map.pickup_points).map((code) => (
                <option value={code} key={code}>
                  {pointLabel(code, map.pickup_points)}
                </option>
              ))}
            </select>
          </label>
          <span className="route-arrow">→</span>
          <label>
            <span>卸货点</span>
            <select
              value={dropoff}
              onFocus={() => onSelectionModeChange("dropoff")}
              onChange={(event) => onDropoffChange(event.target.value)}
            >
              {Object.keys(map.dropoff_points).map((code) => (
                <option value={code} key={code}>
                  {pointLabel(code, map.dropoff_points)}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="priority-row">
          <span className="field-title">优先级</span>
          <div className="priority-options" role="radiogroup" aria-label="订单优先级">
            {[1, 2, 3, 4, 5].map((value) => (
              <button
                type="button"
                className={priority === value ? "priority active" : "priority"}
                onClick={() => setPriority(value)}
                aria-pressed={priority === value}
                key={value}
              >
                {value}
              </button>
            ))}
          </div>
          <button className="button button-primary create-button" type="submit" disabled={submitting}>
            {submitting ? "正在创建…" : "创建订单"}
          </button>
        </div>
      </form>
    </section>
  );
}
