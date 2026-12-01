import { useMemo, useState } from "react";

import type { Order, OrderStatus } from "../types";

const STATUS_LABELS: Record<OrderStatus, string> = {
  WAITING: "等待中",
  ASSIGNED: "已分配",
  IN_PROGRESS: "执行中",
  COMPLETED: "已完成",
};

type OrderGroup = "ALL" | "ACTIVE" | "WAITING" | "COMPLETED";
type SortMode = "NEWEST" | "OLDEST" | "PRIORITY" | "STATUS";

interface Props {
  orders: Order[];
  selectedOrderId: number | null;
  onSelectOrder: (orderId: number | null) => void;
}

export function OrderTable({ orders, selectedOrderId, onSelectOrder }: Props) {
  const [group, setGroup] = useState<OrderGroup>("ALL");
  const [query, setQuery] = useState("");
  const [statusFilter, setStatusFilter] = useState<OrderStatus | "ALL">("ALL");
  const [sortMode, setSortMode] = useState<SortMode>("NEWEST");

  const counts = {
    ALL: orders.length,
    ACTIVE: orders.filter(
      (order) => order.status === "ASSIGNED" || order.status === "IN_PROGRESS",
    ).length,
    WAITING: orders.filter((order) => order.status === "WAITING").length,
    COMPLETED: orders.filter((order) => order.status === "COMPLETED").length,
  };

  const visibleOrders = useMemo(() => {
    const normalized = query.trim().toLowerCase().replace(/^#/, "");
    const statusRank: Record<OrderStatus, number> = {
      IN_PROGRESS: 0,
      ASSIGNED: 1,
      WAITING: 2,
      COMPLETED: 3,
    };

    return orders
      .filter((order) => {
        if (
          group === "ACTIVE" &&
          !["ASSIGNED", "IN_PROGRESS"].includes(order.status)
        ) {
          return false;
        }
        if (group === "WAITING" && order.status !== "WAITING") return false;
        if (group === "COMPLETED" && order.status !== "COMPLETED") return false;
        if (statusFilter !== "ALL" && order.status !== statusFilter) return false;
        if (!normalized) return true;
        return [
          String(order.id),
          order.assigned_robot_id ? `r${order.assigned_robot_id}` : "",
          order.pickup_code.toLowerCase(),
          order.dropoff_code.toLowerCase(),
        ].some((value) => value.includes(normalized));
      })
      .sort((a, b) => {
        if (sortMode === "OLDEST") return a.id - b.id;
        if (sortMode === "PRIORITY") {
          return b.priority - a.priority || b.id - a.id;
        }
        if (sortMode === "STATUS") {
          return statusRank[a.status] - statusRank[b.status] || b.id - a.id;
        }
        return b.id - a.id;
      });
  }, [group, orders, query, sortMode, statusFilter]);

  const selectOrder = (orderId: number) => {
    onSelectOrder(selectedOrderId === orderId ? null : orderId);
  };

  return (
    <section className="panel order-table-panel">
      <div className="table-heading order-table-heading">
        <div>
          <span className="eyebrow">任务队列</span>
          <h2>搬运订单</h2>
        </div>
        <span className="table-count">共 {orders.length} 单</span>
      </div>

      <div
        className="order-filter-tabs"
        role="tablist"
        aria-label="订单状态分组"
      >
        {([
          ["ALL", "全部"],
          ["ACTIVE", "执行中"],
          ["WAITING", "等待中"],
          ["COMPLETED", "已完成"],
        ] as Array<[OrderGroup, string]>).map(([value, label]) => (
          <button
            type="button"
            role="tab"
            aria-selected={group === value}
            className={group === value ? "active" : ""}
            onClick={() => setGroup(value)}
            key={value}
          >
            {label} <b>{counts[value]}</b>
          </button>
        ))}
      </div>

      <div className="order-table-tools">
        <label className="order-search">
          <span aria-hidden="true">⌕</span>
          <input
            value={query}
            onChange={(event) => setQuery(event.target.value)}
            placeholder="搜索订单或机器人"
            aria-label="搜索订单或机器人"
          />
        </label>
        <select
          value={statusFilter}
          onChange={(event) =>
            setStatusFilter(event.target.value as OrderStatus | "ALL")
          }
          aria-label="状态筛选"
        >
          <option value="ALL">全部状态</option>
          {Object.entries(STATUS_LABELS).map(([value, label]) => (
            <option value={value} key={value}>
              {label}
            </option>
          ))}
        </select>
        <select
          value={sortMode}
          onChange={(event) => setSortMode(event.target.value as SortMode)}
          aria-label="订单排序"
        >
          <option value="NEWEST">最新创建</option>
          <option value="OLDEST">最早创建</option>
          <option value="PRIORITY">优先级最高</option>
          <option value="STATUS">按状态排序</option>
        </select>
      </div>

      <div className="table-scroll order-table-scroll">
        <table>
          <thead>
            <tr>
              <th className="numeric">编号</th>
              <th>取货点</th>
              <th>卸货点</th>
              <th className="numeric">优先级</th>
              <th>状态</th>
              <th>机器人</th>
              <th className="numeric">创建 Tick</th>
              <th className="numeric">完成 Tick</th>
            </tr>
          </thead>
          <tbody>
            {visibleOrders.length === 0 ? (
              <tr>
                <td className="empty-table" colSpan={8}>
                  没有符合当前筛选条件的订单
                </td>
              </tr>
            ) : (
              visibleOrders.map((order) => {
                const active =
                  order.status === "ASSIGNED" || order.status === "IN_PROGRESS";
                const rowClassName = [
                  active && "active-order-row",
                  order.status === "COMPLETED" && "completed-order-row",
                  selectedOrderId === order.id && "selected-order-row",
                ]
                  .filter(Boolean)
                  .join(" ");

                return (
                  <tr
                    className={rowClassName}
                    tabIndex={0}
                    aria-selected={selectedOrderId === order.id}
                    onClick={() => selectOrder(order.id)}
                    onKeyDown={(event) => {
                      if (event.key === "Enter" || event.key === " ") {
                        event.preventDefault();
                        selectOrder(order.id);
                      }
                    }}
                    key={order.id}
                  >
                    <td className="numeric">
                      <strong>#{order.id}</strong>
                    </td>
                    <td>
                      <b>{order.pickup_code}</b>{" "}
                      <span className="coordinate">
                        ({order.pickup.x},{order.pickup.y})
                      </span>
                    </td>
                    <td>
                      <b>{order.dropoff_code}</b>{" "}
                      <span className="coordinate">
                        ({order.dropoff.x},{order.dropoff.y})
                      </span>
                    </td>
                    <td className="numeric">
                      <span
                        className={`priority-badge priority-${order.priority}`}
                      >
                        P{order.priority}
                      </span>
                    </td>
                    <td>
                      <span
                        className={`state-tag order-state-${order.status.toLowerCase()}`}
                      >
                        {STATUS_LABELS[order.status]}
                      </span>
                    </td>
                    <td>
                      {order.assigned_robot_id
                        ? `R${order.assigned_robot_id}`
                        : "—"}
                    </td>
                    <td className="numeric mono">{order.created_tick}</td>
                    <td className="numeric mono">
                      {order.completed_tick ?? "—"}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </section>
  );
}
