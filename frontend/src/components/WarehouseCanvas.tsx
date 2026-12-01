import { useEffect, useRef, useState, type MouseEvent } from "react";

import type { Order, PointSelectionMode, Position, SimulationState } from "../types";
import { drawWarehouse } from "../utils/canvas";

interface Props {
  state: SimulationState;
  pickupCode: string;
  dropoffCode: string;
  selectionMode: PointSelectionMode;
  onCellSelect: (position: Position) => void;
  selectedRobotId: number | null;
  selectedOrder: Order | null;
  onRobotFocus: (robotId: number | null) => void;
}

const MIN_ZOOM = 0.75;
const MAX_ZOOM = 1;
const ZOOM_STEP = 0.25;

export function WarehouseCanvas({
  state,
  pickupCode,
  dropoffCode,
  selectionMode,
  onCellSelect,
  selectedRobotId,
  selectedOrder,
  onRobotFocus,
}: Props) {
  const viewportRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const robotTrailsRef = useRef<Record<number, Position[]>>({});
  const previousTickRef = useRef(state.tick);
  const [zoom, setZoom] = useState(1);
  const [showGrid, setShowGrid] = useState(true);
  const [showPaths, setShowPaths] = useState(true);
  const [showLabels, setShowLabels] = useState(true);

  useEffect(() => {
    const viewport = viewportRef.current;
    const canvas = canvasRef.current;
    if (!viewport || !canvas) return undefined;

    if (state.tick < previousTickRef.current || state.tick === 0) {
      robotTrailsRef.current = {};
    }
    state.robots.forEach((robot) => {
      const trail = robotTrailsRef.current[robot.id] ?? [];
      const lastPoint = trail[trail.length - 1];
      if (!lastPoint || lastPoint.x !== robot.position.x || lastPoint.y !== robot.position.y) {
        robotTrailsRef.current[robot.id] = [...trail.slice(-399), robot.position];
      }
    });
    previousTickRef.current = state.tick;

    const render = () => {
      const cssWidth = Math.max(1, viewport.clientWidth * zoom);
      const cssHeight = cssWidth * (state.map.height / state.map.width);
      const pixelRatio = window.devicePixelRatio || 1;
      canvas.style.width = `${cssWidth}px`;
      canvas.style.height = `${cssHeight}px`;
      canvas.width = Math.round(cssWidth * pixelRatio);
      canvas.height = Math.round(cssHeight * pixelRatio);
      const context = canvas.getContext("2d");
      if (!context) return;
      context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
      drawWarehouse(context, state, cssWidth, cssHeight, {
        pickupCode,
        dropoffCode,
        mode: selectionMode,
        showGrid,
        showPaths,
        showLabels,
        selectedRobotId,
        robotTrails: robotTrailsRef.current,
        selectedOrder,
      });
    };

    render();
    const observer = new ResizeObserver(render);
    observer.observe(viewport);
    return () => observer.disconnect();
  }, [
    dropoffCode,
    pickupCode,
    selectedOrder,
    selectedRobotId,
    selectionMode,
    showGrid,
    showLabels,
    showPaths,
    state,
    zoom,
  ]);

  const selectCell = (event: MouseEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const bounds = canvas.getBoundingClientRect();
    const cellSize = Math.min(
      bounds.width / state.map.width,
      bounds.height / state.map.height,
    );
    const offsetX = (bounds.width - cellSize * state.map.width) / 2;
    const offsetY = (bounds.height - cellSize * state.map.height) / 2;
    const x = Math.floor((event.clientX - bounds.left - offsetX) / cellSize);
    const y = Math.floor((event.clientY - bounds.top - offsetY) / cellSize);
    if (x < 0 || x >= state.map.width || y < 0 || y >= state.map.height) return;

    const robot = state.robots.find((item) => item.position.x === x && item.position.y === y);
    if (robot) {
      onRobotFocus(selectedRobotId === robot.id ? null : robot.id);
      return;
    }
    onCellSelect({ x, y });
  };

  const fitCanvas = () => {
    setZoom(1);
    const viewport = viewportRef.current;
    if (viewport) viewport.scrollTop = 0;
  };

  return (
    <div className="map-workspace">
      <div className="map-toolbar" aria-label="地图工具栏">
        <div className="map-zoom-controls">
          <button
            type="button"
            onClick={() => setZoom((current) => Math.max(MIN_ZOOM, current - ZOOM_STEP))}
            disabled={zoom <= MIN_ZOOM}
            title="缩小地图"
            aria-label="缩小地图"
          >
            −
          </button>
          <span>{Math.round(zoom * 100)}%</span>
          <button
            type="button"
            onClick={() => setZoom((current) => Math.min(MAX_ZOOM, current + ZOOM_STEP))}
            disabled={zoom >= MAX_ZOOM}
            title="放大地图"
            aria-label="放大地图"
          >
            ＋
          </button>
          <button type="button" className="fit-button" onClick={fitCanvas}>适应画布</button>
        </div>

        <div className="map-layer-controls">
          <label>
            <input type="checkbox" checked={showGrid} onChange={(event) => setShowGrid(event.target.checked)} />
            <span>网格</span>
          </label>
          <label>
            <input type="checkbox" checked={showPaths} onChange={(event) => setShowPaths(event.target.checked)} />
            <span>路径</span>
          </label>
          <label>
            <input type="checkbox" checked={showLabels} onChange={(event) => setShowLabels(event.target.checked)} />
            <span>编号</span>
          </label>
          <select
            aria-label="聚焦机器人"
            value={selectedRobotId ?? ""}
            onChange={(event) => onRobotFocus(event.target.value ? Number(event.target.value) : null)}
          >
            <option value="">全部机器人</option>
            {state.robots.map((robot) => (
              <option value={robot.id} key={robot.id}>聚焦 {robot.code}</option>
            ))}
          </select>
        </div>
      </div>

      <div className="map-canvas-frame">
        <div className="warehouse-canvas-viewport" ref={viewportRef}>
          <canvas
            ref={canvasRef}
            onClick={selectCell}
            title="单击机器人可聚焦；单击 P/D 格位可选择订单点位"
            aria-label="仓库数字孪生地图，显示货架、取卸货点、机器人与规划路径"
          />
        </div>
        <div className="map-legend" aria-label="地图图例">
          <span><i className="legend-road" />道路</span>
          <span><i className="legend-shelf" />货架</span>
          <span><i className="legend-pickup" />取货</span>
          <span><i className="legend-dropoff" />卸货</span>
          <span><i className="legend-wall" />边界</span>
        </div>
      </div>
      <div className="map-caption">
        <span>{selectedOrder ? `订单 #${selectedOrder.id} 的取卸货点与规划路径已高亮` : "单击机器人可聚焦，再次单击取消"}</span>
        <span>实线为已走轨迹，长虚线为剩余路径</span>
      </div>
    </div>
  );
}
