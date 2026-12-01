import { useEffect, useState } from "react";

import { api } from "./api";
import { MetricsPanel } from "./components/MetricsPanel";
import { OrderForm } from "./components/OrderForm";
import { OrderTable } from "./components/OrderTable";
import { RobotTable } from "./components/RobotTable";
import { SimulationControls } from "./components/SimulationControls";
import { WarehouseCanvas } from "./components/WarehouseCanvas";
import type {
  PointSelectionMode,
  Position,
  SimulationState,
  SimulationStatus,
} from "./types";
import {
  connectSimulationSocket,
  type ConnectionState,
} from "./websocket";

const SIMULATION_LABELS: Record<SimulationStatus, string> = {
  STOPPED: "已停止",
  RUNNING: "运行中",
  PAUSED: "已暂停",
};

interface Notice {
  type: "success" | "error";
  text: string;
}

function App() {
  const [state, setState] = useState<SimulationState | null>(null);
  const [connection, setConnection] = useState<ConnectionState>("connecting");
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [pickupCode, setPickupCode] = useState("P1");
  const [dropoffCode, setDropoffCode] = useState("D1");
  const [selectionMode, setSelectionMode] = useState<PointSelectionMode>("pickup");
  const [selectedRobotId, setSelectedRobotId] = useState<number | null>(null);
  const [selectedOrderId, setSelectedOrderId] = useState<number | null>(null);

  useEffect(() => {
    api.getState().then(setState).catch((error: Error) => {
      setNotice({ type: "error", text: `无法读取初始状态：${error.message}` });
    });
    return connectSimulationSocket(setState, setConnection);
  }, []);

  useEffect(() => {
    if (!notice) return undefined;
    const timer = window.setTimeout(() => setNotice(null), 3600);
    return () => window.clearTimeout(timer);
  }, [notice]);

  useEffect(() => {
    if (!state || selectedOrderId === null) return;
    if (!state.orders.some((order) => order.id === selectedOrderId)) {
      setSelectedOrderId(null);
    }
  }, [selectedOrderId, state]);

  const runAction = async (
    label: string,
    task: () => Promise<SimulationState>,
    successText?: string,
  ) => {
    setBusyAction(label);
    try {
      const nextState = await task();
      setState(nextState);
      if (successText) setNotice({ type: "success", text: successText });
    } catch (error) {
      setNotice({
        type: "error",
        text: error instanceof Error ? error.message : "操作失败，请检查后端服务",
      });
    } finally {
      setBusyAction(null);
    }
  };

  const createOrder = async (pickup: string, dropoff: string, priority: number) => {
    setBusyAction("create-order");
    try {
      const order = await api.createOrder(pickup, dropoff, priority);
      setState(await api.getState());
      setNotice({ type: "success", text: `订单 #${order.id} 已进入调度队列` });
    } catch (error) {
      setNotice({
        type: "error",
        text: error instanceof Error ? error.message : "订单创建失败",
      });
      throw error;
    } finally {
      setBusyAction(null);
    }
  };

  const selectMapPoint = (position: Position) => {
    if (!state) return;
    const pickupMatch = Object.entries(state.map.pickup_points).find(
      ([, point]) => point.x === position.x && point.y === position.y,
    );
    if (pickupMatch) {
      setPickupCode(pickupMatch[0]);
      setSelectionMode("pickup");
      return;
    }

    const dropoffMatch = Object.entries(state.map.dropoff_points).find(
      ([, point]) => point.x === position.x && point.y === position.y,
    );
    if (dropoffMatch) {
      setDropoffCode(dropoffMatch[0]);
      setSelectionMode("dropoff");
      return;
    }

    setNotice({
      type: "error",
      text: "请选择标记为 P 或 D 的合法格位",
    });
  };

  const saveRun = async () => {
    setBusyAction("save");
    try {
      const run = await api.saveRun();
      setNotice({ type: "success", text: `实验 #${run.id} 已保存到 SQLite` });
    } catch (error) {
      setNotice({
        type: "error",
        text: error instanceof Error ? error.message : "实验保存失败",
      });
    } finally {
      setBusyAction(null);
    }
  };

  const selectRobot = (robotId: number | null) => {
    setSelectedRobotId(robotId);
    if (robotId === null || !state) {
      setSelectedOrderId(null);
      return;
    }
    const robot = state.robots.find((item) => item.id === robotId);
    setSelectedOrderId(robot?.current_order_id ?? null);
  };

  const selectOrder = (orderId: number | null) => {
    setSelectedOrderId(orderId);
    if (orderId === null || !state) {
      setSelectedRobotId(null);
      return;
    }
    const order = state.orders.find((item) => item.id === orderId);
    const isActive = order?.status === "ASSIGNED" || order?.status === "IN_PROGRESS";
    setSelectedRobotId(isActive ? order?.assigned_robot_id ?? null : null);
  };

  const openOrderForm = () => {
    setSelectionMode("pickup");
    document.getElementById("order-form")?.scrollIntoView({ behavior: "smooth", block: "center" });
  };

  if (!state) {
    return (
      <main className="loading-screen">
        <div className="loading-mark"><span /><span /><span /></div>
        <p>正在连接仓库数字孪生服务…</p>
        {notice && <div className={`notice ${notice.type}`}>{notice.text}</div>}
      </main>
    );
  }

  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="brand-block">
          <div className="brand-mark" aria-hidden="true">
            <span className="brand-grid">▦</span>
          </div>
          <div className="brand-copy">
            <h1>多机器人协同调度</h1>
            <span className="brand-subtitle">仓库数字孪生</span>
          </div>
        </div>
        <div className="header-status">
          <label className="scene-selector">
            <span>场景</span>
            <select aria-label="仓库场景" defaultValue="default"><option value="default">默认仓库</option></select>
          </label>
          <span className="header-tick">Tick <strong>{state.tick.toString().padStart(4, "0")}</strong></span>
          <span className={`simulation-status simulation-${state.simulation_status.toLowerCase()}`}>
            <i />{SIMULATION_LABELS[state.simulation_status]}
          </span>
          <div className={`connection-indicator connection-${connection}`}>
            <span className="connection-dot" />
            {connection === "connected" ? "实时连接" : connection === "connecting" ? "连接中" : "等待重连"}
          </div>
        </div>
      </header>

      <main className="dashboard">
        <section className="main-grid">
          <div className="twin-column">
            <section className="panel twin-panel">
              <div className="twin-heading">
                <div>
                  <span className="eyebrow">实时地图 · 20 × 14 网格</span>
                  <h2>仓库数字孪生</h2>
                </div>
                <div className="live-pill"><span /> 实时</div>
              </div>
              <WarehouseCanvas
                state={state}
                pickupCode={pickupCode}
                dropoffCode={dropoffCode}
                selectionMode={selectionMode}
                onCellSelect={selectMapPoint}
                selectedRobotId={selectedRobotId}
                selectedOrder={state.orders.find((order) => order.id === selectedOrderId) ?? null}
                onRobotFocus={selectRobot}
              />
            </section>
          </div>

          <aside className="operations-column panel operations-panel">
            <SimulationControls
              status={state.simulation_status}
              speed={state.speed}
              busyAction={busyAction}
              onControl={(action) =>
                runAction(
                  action,
                  () => api.control(action),
                  action === "reset"
                    ? "内存仿真已重置，历史数据库保留"
                    : action === "stop"
                      ? "仿真已停止，当前现场已保留"
                      : action === "step"
                        ? "已推进一个 Tick"
                        : undefined,
                )
              }
              onSpeed={(speed) => runAction("speed", () => api.setSpeed(speed), `倍速已切换为 ${speed}×`)}
              onSave={saveRun}
            />
            <OrderForm
              map={state.map}
              pickup={pickupCode}
              dropoff={dropoffCode}
              selectionMode={selectionMode}
              onPickupChange={setPickupCode}
              onDropoffChange={setDropoffCode}
              onSelectionModeChange={setSelectionMode}
              onCreate={createOrder}
            />
            <div className="system-note">
              <div className="system-note-icon">路径</div>
              <div>
                <strong>调度规则</strong>
                <p>每个 Tick 先分配订单，再统一处理机器人移动冲突。</p>
              </div>
            </div>
          </aside>
        </section>

        <MetricsPanel metrics={state.metrics} />

        <section className="tables-grid">
          <RobotTable
            robots={state.robots}
            orders={state.orders}
            selectedRobotId={selectedRobotId}
            onSelectRobot={selectRobot}
            onCreateOrder={openOrderForm}
          />
          <OrderTable orders={state.orders} selectedOrderId={selectedOrderId} onSelectOrder={selectOrder} />
        </section>
      </main>

      <footer>
        <span>智能仓储调度系统 v1.0</span>
        <span>FastAPI · React · A* · WebSocket · SQLite</span>
        <span>逻辑位置以服务端 Tick 快照为准</span>
      </footer>

      {notice && (
        <div className={`notice ${notice.type}`} role="status">
          <span>{notice.type === "success" ? "✓" : "!"}</span>
          {notice.text}
        </div>
      )}
    </div>
  );
}

export default App;
