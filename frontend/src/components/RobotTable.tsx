import type { Order, Robot, RobotStatus } from "../types";

const STATUS_LABELS: Record<RobotStatus, string> = {
  IDLE: "空闲",
  MOVING_TO_PICKUP: "执行中",
  PICKING: "取货中",
  MOVING_TO_DROPOFF: "执行中",
  DROPPING: "卸货中",
  RETURNING_TO_PARK: "返航中",
  WAITING: "避碰等待",
};

const STATUS_DESCRIPTIONS: Record<RobotStatus, string> = {
  IDLE: "等待调度任务",
  MOVING_TO_PICKUP: "前往取货点",
  PICKING: "正在取货",
  MOVING_TO_DROPOFF: "前往卸货点",
  DROPPING: "正在卸货",
  RETURNING_TO_PARK: "任务完成，返回停车位",
  WAITING: "等待冲突裁决",
};

interface Props {
  robots: Robot[];
  orders: Order[];
  selectedRobotId: number | null;
  onSelectRobot: (robotId: number | null) => void;
  onCreateOrder: () => void;
}

function progressFor(robot: Robot) {
  if (robot.task_total_steps <= 0) return 0;
  return Math.min(
    100,
    Math.round((robot.task_completed_steps / robot.task_total_steps) * 100),
  );
}

export function RobotTable({
  robots,
  orders,
  selectedRobotId,
  onSelectRobot,
  onCreateOrder,
}: Props) {
  return (
    <section className="panel fleet-panel">
      <div className="table-heading fleet-heading">
        <div>
          <span className="eyebrow">机器人状态</span>
          <h2>机器人车队</h2>
        </div>
        <div className="fleet-heading-actions">
          <span className="table-count">{robots.length} 台在线</span>
          <button
            className="button fleet-create-button"
            type="button"
            onClick={onCreateOrder}
          >
            ＋ 创建订单
          </button>
        </div>
      </div>

      <div className="robot-card-grid">
        {robots.map((robot, index) => {
          const order = orders.find((item) => item.id === robot.current_order_id);
          const progress = progressFor(robot);
          const selected = selectedRobotId === robot.id;
          const statusTone =
            robot.status === "IDLE"
              ? "idle"
              : robot.status === "WAITING"
                ? "warning"
                : "active";

          return (
            <button
              className={`robot-status-card robot-accent-${(index % 5) + 1}${selected ? " selected" : ""}`}
              type="button"
              aria-pressed={selected}
              onClick={() => onSelectRobot(selected ? null : robot.id)}
              key={robot.id}
            >
              <span className="robot-card-topline">
                <strong>{robot.code}</strong>
                <span className={`robot-card-status status-tone-${statusTone}`}>
                  <i />
                  {STATUS_LABELS[robot.status]}
                </span>
              </span>
              <span className="robot-task-line">
                {order
                  ? `订单 #${order.id} · ${STATUS_DESCRIPTIONS[robot.status]}`
                  : STATUS_DESCRIPTIONS[robot.status]}
              </span>
              <span className="robot-position">
                当前位置 <b>({robot.position.x}, {robot.position.y})</b>
              </span>

              {robot.task_total_steps > 0 && robot.status !== "IDLE" && (
                <span className="robot-progress-block">
                  <span className="robot-progress-track">
                    <i style={{ width: `${progress}%` }} />
                  </span>
                  <b>{progress}%</b>
                </span>
              )}

              <span className="robot-card-stats">
                {robot.status === "IDLE" ? (
                  <span>累计移动 <b>{robot.total_distance}</b> 格</span>
                ) : (
                  <>
                    <span>剩余 <b>{robot.path.length}</b> 格</span>
                    <span>累计 <b>{robot.total_distance}</b> 格</span>
                    {robot.wait_ticks > 0 && (
                      <span className="robot-warning">
                        等待 {robot.wait_ticks} Tick
                      </span>
                    )}
                  </>
                )}
              </span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
