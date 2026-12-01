"""订单领域校验服务。"""

from app.domain.enums import CellType
from app.domain.warehouse_map import DROPOFF_POINTS, PICKUP_POINTS, WarehouseMap


def validate_point_types(
    warehouse_map: WarehouseMap,
    pickup_code: str,
    dropoff_code: str,
) -> None:
    """确认编码存在且实际单元类型与取卸货语义一致。"""

    pickup = PICKUP_POINTS.get(pickup_code)
    dropoff = DROPOFF_POINTS.get(dropoff_code)
    if pickup is None or warehouse_map.cell_at(pickup) is not CellType.PICKUP:
        raise ValueError("无效的取货点")
    if dropoff is None or warehouse_map.cell_at(dropoff) is not CellType.DROPOFF:
        raise ValueError("无效的卸货点")
