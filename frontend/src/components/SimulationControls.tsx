import { useState } from "react";

import type { SimulationAction } from "../api";
import type { SimulationStatus } from "../types";

interface Props {
  status: SimulationStatus;
  speed: number;
  busyAction: string | null;
  onControl: (action: SimulationAction) => Promise<void>;
  onSpeed: (speed: number) => Promise<void>;
  onSave: () => Promise<void>;
}

const STATUS_TEXT: Record<SimulationStatus, string> = {
  STOPPED: "已停止",
  RUNNING: "运行中",
  PAUSED: "已暂停",
};

export function SimulationControls({
  status,
  speed,
  busyAction,
  onControl,
  onSpeed,
  onSave,
}: Props) {
  const [confirmingReset, setConfirmingReset] = useState(false);
  const disabled = busyAction !== null;
  const disabledHint = disabled ? "正在处理上一项操作，请稍候" : undefined;

  const actionButton = (
    action: SimulationAction,
    label: string,
    className: string,
    icon: string,
  ) => (
    <button
      className={className}
      onClick={() => void onControl(action)}
      disabled={disabled}
      title={disabledHint}
      type="button"
    >
      <span className="button-icon">{icon}</span>{label}
    </button>
  );

  const resetButton = (
    <button
      className="button button-danger button-text"
      onClick={() => setConfirmingReset(true)}
      disabled={disabled}
      title={disabledHint}
      type="button"
    >
      <span className="button-icon">↺</span>重置
    </button>
  );

  return (
    <section className="control-panel">
      <div className="section-heading">
        <div>
          <span className="eyebrow">运行控制</span>
          <h2>仿真控制</h2>
        </div>
        <span className={`status-chip status-${status.toLowerCase()}`}>
          <i />{STATUS_TEXT[status]}
        </span>
      </div>

      <div className={`control-actions control-actions-${status.toLowerCase()}`}>
        {status === "STOPPED" && (
          <>
            {actionButton("start", "开始仿真", "button button-primary button-main", "▶")}
            {resetButton}
          </>
        )}
        {status === "RUNNING" && (
          <>
            {actionButton("pause", "暂停仿真", "button button-primary button-main", "Ⅱ")}
            {actionButton("stop", "停止", "button", "■")}
            {resetButton}
          </>
        )}
        {status === "PAUSED" && (
          <>
            {actionButton("resume", "继续仿真", "button button-primary button-main", "▶")}
            {actionButton("step", "单步执行", "button", "↦")}
            {resetButton}
          </>
        )}
      </div>

      <p className="control-hint" aria-live="polite">
        {status === "RUNNING" && "任务正在自动推进，可暂停检查状态或停止并保留现场。"}
        {status === "PAUSED" && "自动推进已暂停，可继续运行或逐 Tick 检查调度结果。"}
        {status === "STOPPED" && "当前不会推进 Tick，开始后将从现有状态继续。"}
      </p>

      <div className="control-footer">
        <label>
          <span>运行倍速</span>
          <select
            value={speed}
            onChange={(event) => void onSpeed(Number(event.target.value))}
            disabled={disabled}
            title={disabledHint}
          >
            <option value={0.5}>0.5×</option>
            <option value={1}>1×</option>
            <option value={2}>2×</option>
            <option value={4}>4×</option>
          </select>
        </label>
        <button
          className="button button-save"
          onClick={() => void onSave()}
          disabled={disabled}
          title={disabledHint}
          type="button"
        >
          保存实验
        </button>
      </div>

      {confirmingReset && (
        <div className="confirm-backdrop" role="presentation">
          <div className="confirm-dialog" role="dialog" aria-modal="true" aria-labelledby="reset-title">
            <strong id="reset-title">确认重置当前实验？</strong>
            <p>Tick、内存订单、机器人位置和实时统计将恢复初始状态，数据库历史记录不会删除。</p>
            <div className="confirm-actions">
              <button className="button" onClick={() => setConfirmingReset(false)} type="button">
                取消
              </button>
              <button
                className="button button-confirm-danger"
                onClick={() => {
                  setConfirmingReset(false);
                  void onControl("reset");
                }}
                type="button"
              >
                确认重置
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
