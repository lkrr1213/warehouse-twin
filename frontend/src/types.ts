export type CellType = "ROAD" | "SHELF" | "PICKUP" | "DROPOFF" | "WALL";
export type RobotStatus =
  | "IDLE"
  | "MOVING_TO_PICKUP"
  | "PICKING"
  | "MOVING_TO_DROPOFF"
  | "DROPPING"
  | "RETURNING_TO_PARK"
  | "WAITING";
export type OrderStatus =
  | "WAITING"
  | "ASSIGNED"
  | "IN_PROGRESS"
  | "COMPLETED";
export type SimulationStatus = "STOPPED" | "RUNNING" | "PAUSED";
export type PointSelectionMode = "pickup" | "dropoff";

export interface Position {
  x: number;
  y: number;
}

export interface WarehouseMapData {
  width: number;
  height: number;
  cells: CellType[][];
  pickup_points: Record<string, Position>;
  dropoff_points: Record<string, Position>;
  robot_initial_positions: Record<string, Position>;
}

export interface Robot {
  id: number;
  code: string;
  position: Position;
  initial_position: Position;
  status: RobotStatus;
  current_order_id: number | null;
  path: Position[];
  total_distance: number;
  busy_ticks: number;
  wait_ticks: number;
  task_priority: number;
  task_total_steps: number;
  task_completed_steps: number;
}

export interface Order {
  id: number;
  pickup: Position;
  pickup_code: string;
  dropoff: Position;
  dropoff_code: string;
  priority: number;
  status: OrderStatus;
  assigned_robot_id: number | null;
  created_tick: number;
  assigned_tick: number | null;
  completed_tick: number | null;
}

export interface Metrics {
  tick: number;
  total_orders: number;
  completed_orders: number;
  waiting_orders: number;
  active_orders: number;
  average_completion_ticks: number;
  total_distance: number;
  utilization: number;
  conflict_count: number;
}

export interface SimulationState {
  tick: number;
  simulation_status: SimulationStatus;
  speed: number;
  map: WarehouseMapData;
  robots: Robot[];
  orders: Order[];
  metrics: Metrics;
}

export interface SimulationRun {
  id: number;
  saved_at: string;
  total_ticks: number;
  total_orders: number;
  completed_orders: number;
  average_completion_ticks: number;
  total_distance: number;
  utilization: number;
  conflict_count: number;
}

export interface SimulationMessage {
  type: "simulation_state";
  data: SimulationState;
}
