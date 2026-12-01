import type { CellType, Order, PointSelectionMode, Position, SimulationState, WarehouseMapData } from "../types";

const ROBOT_COLORS = ["#167d8d", "#5367a8", "#bd7624", "#b85668", "#3d805b"];

const CELL_COLORS: Record<CellType, string> = {
  ROAD: "#fafbfa",
  SHELF: "#d8dddb",
  PICKUP: "#edf5f1",
  DROPOFF: "#fbf1e4",
  WALL: "#313a37",
};

export interface MapViewOptions {
  pickupCode: string;
  dropoffCode: string;
  mode: PointSelectionMode;
  showGrid: boolean;
  showPaths: boolean;
  showLabels: boolean;
  selectedRobotId: number | null;
  robotTrails: Record<number, Array<{ x: number; y: number }>>;
  selectedOrder: Order | null;
}

function findOrderRoute(map: WarehouseMapData, start: Position, end: Position): Position[] {
  const key = (point: Position) => `${point.x},${point.y}`;
  const queue: Position[] = [start];
  const previous = new Map<string, Position | null>([[key(start), null]]);
  const directions = [[1, 0], [-1, 0], [0, 1], [0, -1]];

  for (let cursor = 0; cursor < queue.length; cursor += 1) {
    const current = queue[cursor];
    if (current.x === end.x && current.y === end.y) break;
    directions.forEach(([dx, dy]) => {
      const next = { x: current.x + dx, y: current.y + dy };
      if (next.x < 0 || next.x >= map.width || next.y < 0 || next.y >= map.height) return;
      if (["WALL", "SHELF"].includes(map.cells[next.y][next.x])) return;
      if (previous.has(key(next))) return;
      previous.set(key(next), current);
      queue.push(next);
    });
  }

  if (!previous.has(key(end))) return [start, end];
  const route: Position[] = [];
  let current: Position | null = end;
  while (current) {
    route.push(current);
    current = previous.get(key(current)) ?? null;
  }
  return route.reverse();
}

function roundedRect(
  context: CanvasRenderingContext2D,
  x: number,
  y: number,
  width: number,
  height: number,
  radius: number,
) {
  context.beginPath();
  context.roundRect(x, y, width, height, radius);
}

function drawShelfTexture(
  context: CanvasRenderingContext2D,
  left: number,
  top: number,
  cellSize: number,
) {
  const inset = Math.max(4, cellSize * 0.18);
  context.strokeStyle = "#99a39f";
  context.lineWidth = Math.max(1, cellSize * 0.035);
  context.beginPath();
  context.moveTo(left + inset, top + inset * 0.8);
  context.lineTo(left + inset, top + cellSize - inset * 0.8);
  context.moveTo(left + cellSize - inset, top + inset * 0.8);
  context.lineTo(left + cellSize - inset, top + cellSize - inset * 0.8);
  for (let line = 1; line <= 3; line += 1) {
    const y = top + (cellSize * line) / 4;
    context.moveTo(left + inset, y);
    context.lineTo(left + cellSize - inset, y);
  }
  context.stroke();
}

function drawPath(
  context: CanvasRenderingContext2D,
  points: Array<{ x: number; y: number }>,
  color: string,
  cellSize: number,
  offsetX: number,
  offsetY: number,
  emphasis: number,
) {
  if (points.length < 2) return;
  const trace = () => {
    context.beginPath();
    context.moveTo(
      offsetX + (points[0].x + 0.5) * cellSize,
      offsetY + (points[0].y + 0.5) * cellSize,
    );
    points.slice(1).forEach((point) => {
      context.lineTo(
        offsetX + (point.x + 0.5) * cellSize,
        offsetY + (point.y + 0.5) * cellSize,
      );
    });
  };

  context.save();
  trace();
  context.setLineDash([]);
  context.strokeStyle = color;
  context.globalAlpha = 0.2 * emphasis;
  context.lineWidth = Math.max(6, cellSize * 0.15);
  context.stroke();

  trace();
  context.setLineDash([Math.max(9, cellSize * 0.28), Math.max(5, cellSize * 0.14)]);
  context.strokeStyle = color;
  context.globalAlpha = 0.95 * emphasis;
  context.lineWidth = 2;
  context.lineCap = "round";
  context.lineJoin = "round";
  context.stroke();
  context.restore();
}

function drawTravelledPath(
  context: CanvasRenderingContext2D,
  points: Array<{ x: number; y: number }>,
  color: string,
  cellSize: number,
  offsetX: number,
  offsetY: number,
  emphasis: number,
) {
  if (points.length < 2) return;
  context.save();
  context.beginPath();
  context.moveTo(
    offsetX + (points[0].x + 0.5) * cellSize,
    offsetY + (points[0].y + 0.5) * cellSize,
  );
  points.slice(1).forEach((point) => {
    context.lineTo(
      offsetX + (point.x + 0.5) * cellSize,
      offsetY + (point.y + 0.5) * cellSize,
    );
  });
  context.setLineDash([]);
  context.strokeStyle = color;
  context.globalAlpha = 0.28 * emphasis;
  context.lineWidth = 2;
  context.lineCap = "round";
  context.lineJoin = "round";
  context.stroke();
  context.restore();
}

function drawSelectedOrderPath(
  context: CanvasRenderingContext2D,
  points: Position[],
  cellSize: number,
  offsetX: number,
  offsetY: number,
) {
  if (points.length < 2) return;
  const trace = () => {
    context.beginPath();
    context.moveTo(offsetX + (points[0].x + 0.5) * cellSize, offsetY + (points[0].y + 0.5) * cellSize);
    points.slice(1).forEach((point) => {
      context.lineTo(offsetX + (point.x + 0.5) * cellSize, offsetY + (point.y + 0.5) * cellSize);
    });
  };

  context.save();
  trace();
  context.strokeStyle = "#2f6f9f";
  context.globalAlpha = 0.16;
  context.lineWidth = Math.max(8, cellSize * 0.2);
  context.stroke();
  trace();
  context.globalAlpha = 0.92;
  context.lineWidth = 3;
  context.lineCap = "round";
  context.lineJoin = "round";
  context.stroke();
  context.restore();
}

function drawServicePoint(
  context: CanvasRenderingContext2D,
  code: string,
  point: { x: number; y: number },
  kind: "pickup" | "dropoff",
  selected: boolean,
  showLabels: boolean,
  cellSize: number,
  offsetX: number,
  offsetY: number,
) {
  const color = kind === "pickup" ? "#1f7a5a" : "#c77819";
  const fill = kind === "pickup" ? "#e5f1eb" : "#f8ead7";
  const left = offsetX + point.x * cellSize;
  const top = offsetY + point.y * cellSize;
  const inset = selected ? 1.5 : 2.5;

  context.save();
  context.fillStyle = fill;
  context.fillRect(left + inset, top + inset, cellSize - inset * 2, cellSize - inset * 2);
  context.strokeStyle = color;
  context.lineWidth = selected ? Math.max(2.5, cellSize * 0.07) : Math.max(1.25, cellSize * 0.035);
  context.strokeRect(left + inset, top + inset, cellSize - inset * 2, cellSize - inset * 2);

  context.fillStyle = color;
  if (showLabels && cellSize >= 28) {
    context.textAlign = "center";
    context.textBaseline = "middle";
    context.font = `700 ${Math.max(8, cellSize * 0.22)}px sans-serif`;
    context.fillText(code, left + cellSize / 2, top + cellSize * 0.4);
    context.font = `500 ${Math.max(7, cellSize * 0.15)}px sans-serif`;
    context.fillText(kind === "pickup" ? "取货" : "卸货", left + cellSize / 2, top + cellSize * 0.66);
  } else {
    context.beginPath();
    context.arc(left + cellSize / 2, top + cellSize / 2, Math.max(3, cellSize * 0.1), 0, Math.PI * 2);
    context.fill();
  }
  context.restore();
}

export function drawWarehouse(
  context: CanvasRenderingContext2D,
  state: SimulationState,
  width: number,
  height: number,
  options: MapViewOptions,
): void {
  const map = state.map;
  const cellSize = Math.min(width / map.width, height / map.height);
  const mapWidth = cellSize * map.width;
  const mapHeight = cellSize * map.height;
  const offsetX = (width - mapWidth) / 2;
  const offsetY = (height - mapHeight) / 2;

  context.clearRect(0, 0, width, height);
  context.fillStyle = "#f1f3f1";
  context.fillRect(0, 0, width, height);

  for (let y = 0; y < map.height; y += 1) {
    for (let x = 0; x < map.width; x += 1) {
      const cell = map.cells[y][x];
      const left = offsetX + x * cellSize;
      const top = offsetY + y * cellSize;
      context.fillStyle = CELL_COLORS[cell];
      context.fillRect(left, top, cellSize, cellSize);

      if (options.showGrid) {
        context.strokeStyle = cell === "WALL" ? "#4c5652" : "#dde4e1";
        context.lineWidth = 1;
        context.strokeRect(left + 0.5, top + 0.5, cellSize - 1, cellSize - 1);
      }
      if (cell === "SHELF") drawShelfTexture(context, left, top, cellSize);
    }
  }

  if (options.showPaths) {
    if (options.selectedOrder) {
      drawSelectedOrderPath(
        context,
        findOrderRoute(map, options.selectedOrder.pickup, options.selectedOrder.dropoff),
        cellSize,
        offsetX,
        offsetY,
      );
    }
    state.robots.forEach((robot, index) => {
      const isFocused = options.selectedRobotId === null || options.selectedRobotId === robot.id;
      const color = ROBOT_COLORS[index % ROBOT_COLORS.length];
      drawTravelledPath(
        context,
        options.robotTrails[robot.id] ?? [],
        color,
        cellSize,
        offsetX,
        offsetY,
        isFocused ? 1 : 0.18,
      );
      if (robot.path.length === 0) return;
      const points = [robot.position, ...robot.path];
      drawPath(
        context,
        points,
        color,
        cellSize,
        offsetX,
        offsetY,
        isFocused ? 1 : 0.18,
      );
    });
  }

  Object.entries(map.pickup_points).forEach(([code, point]) => {
    drawServicePoint(
      context,
      code,
      point,
      "pickup",
      code === (options.selectedOrder?.pickup_code ?? options.pickupCode),
      options.showLabels,
      cellSize,
      offsetX,
      offsetY,
    );
  });
  Object.entries(map.dropoff_points).forEach(([code, point]) => {
    drawServicePoint(
      context,
      code,
      point,
      "dropoff",
      code === (options.selectedOrder?.dropoff_code ?? options.dropoffCode),
      options.showLabels,
      cellSize,
      offsetX,
      offsetY,
    );
  });

  state.robots.forEach((robot, index) => {
    const color = ROBOT_COLORS[index % ROBOT_COLORS.length];
    const centerX = offsetX + (robot.position.x + 0.5) * cellSize;
    const centerY = offsetY + (robot.position.y + 0.5) * cellSize;
    const radius = cellSize * 0.35;
    const isFocused = options.selectedRobotId === null || options.selectedRobotId === robot.id;

    context.save();
    context.globalAlpha = isFocused ? 1 : 0.26;
    context.fillStyle = color;
    context.beginPath();
    context.arc(centerX, centerY, radius, 0, Math.PI * 2);
    context.fill();
    context.strokeStyle = "#ffffff";
    context.lineWidth = Math.max(2, cellSize * 0.06);
    context.stroke();

    if (options.selectedRobotId === robot.id) {
      context.strokeStyle = color;
      context.lineWidth = 2;
      context.beginPath();
      context.arc(centerX, centerY, radius + Math.max(4, cellSize * 0.11), 0, Math.PI * 2);
      context.stroke();
    }

    if (options.showLabels) {
      context.fillStyle = "#ffffff";
      context.font = `800 ${Math.max(9, cellSize * 0.27)}px sans-serif`;
      context.textAlign = "center";
      context.textBaseline = "middle";
      context.fillText(robot.code, centerX, centerY);
    }

    if (robot.current_order_id !== null && options.showLabels && cellSize > 22) {
      const label = `订单 ${robot.current_order_id}`;
      context.font = `700 ${Math.max(8, cellSize * 0.2)}px sans-serif`;
      const labelWidth = context.measureText(label).width + 10;
      const labelHeight = Math.max(16, cellSize * 0.38);
      const preferredX = centerX + radius + 4;
      const labelX = Math.min(offsetX + mapWidth - labelWidth - 3, preferredX);
      const labelY = Math.max(offsetY + 3, centerY - radius - labelHeight * 0.72);
      roundedRect(context, labelX, labelY, labelWidth, labelHeight, 4);
      context.fillStyle = "rgba(255, 255, 255, 0.98)";
      context.fill();
      context.strokeStyle = color;
      context.lineWidth = 1;
      context.stroke();
      context.fillStyle = color;
      context.textAlign = "left";
      context.fillText(label, labelX + 5, labelY + labelHeight / 2);
    }
    context.restore();
  });
}
