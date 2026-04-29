from datetime import datetime
from enum import Enum
from typing import Any, Optional

class Status(Enum):
    """快递状态枚举"""
    PENDING = '待取件'
    PICKED = '已取件'
    OVERDUE = '逾期'
    LOST = '遗失'
    RETURNED = '已退回'

class Express:
    """快递数据模型"""
    
    def __init__(self, express_id=None, express_number='', recipient_name='', 
                 recipient_phone='', pickup_code='', status=Status.PENDING,
                 arrival_time=None, pickup_time=None, cabinet_number='',
                 operator='', notes=''):
        """
        初始化快递对象
        
        参数:
            express_id: 快递ID，数据库主键
            express_number: 快递单号
            recipient_name: 收件人姓名
            recipient_phone: 收件人电话
            pickup_code: 取件码
            status: 快递状态
            arrival_time: 入库时间
            pickup_time: 取件时间
            cabinet_number: 柜号
            operator: 操作员
            notes: 备注
        """
        self.express_id = express_id
        self.express_number = express_number
        self.recipient_name = recipient_name
        self.recipient_phone = recipient_phone
        self.pickup_code = pickup_code
        self.status = status if isinstance(status, Status) else Status(status)
        self.arrival_time = arrival_time if arrival_time else datetime.now()
        self.pickup_time = pickup_time
        self.cabinet_number = cabinet_number
        self.operator = operator
        self.notes = notes
    
    def to_dict(self):
        """将对象转换为字典"""
        return {
            'express_id': self.express_id,
            'express_number': self.express_number,
            'recipient_name': self.recipient_name,
            'recipient_phone': self.recipient_phone,
            'pickup_code': self.pickup_code,
            'status': self.status.value,
            'arrival_time': self.arrival_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(self.arrival_time, datetime) else self.arrival_time,
            'pickup_time': self.pickup_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(self.pickup_time, datetime) and self.pickup_time else self.pickup_time,
            'cabinet_number': self.cabinet_number,
            'operator': self.operator,
            'notes': self.notes
        }
    
    @classmethod
    def _parse_datetime(cls, value: Any) -> Optional[datetime]:
        """
        解析时间值，支持多种格式和类型
        
        参数:
            value: 时间值（可以是 datetime 对象、字符串或 None）
            
        返回:
            datetime 对象或 None
        """
        if value is None:
            return None
        
        if isinstance(value, datetime):
            return value
        
        if isinstance(value, str):
            value = value.strip()
            if not value:
                return None
            
            # 尝试多种时间格式
            formats = [
                '%Y-%m-%d %H:%M:%S',
                '%Y-%m-%d %H:%M',
                '%Y-%m-%d',
                '%Y/%m/%d %H:%M:%S',
                '%Y/%m/%d %H:%M',
                '%Y/%m/%d',
            ]
            
            for fmt in formats:
                try:
                    return datetime.strptime(value, fmt)
                except ValueError:
                    continue
            
            # 如果所有格式都不匹配，返回 None 而不是抛出异常
            return None
        
        return None
    
    @classmethod
    def from_dict(cls, data):
        """从字典创建对象"""
        arrival_time = cls._parse_datetime(data.get('arrival_time'))
        pickup_time = cls._parse_datetime(data.get('pickup_time'))
        
        # 支持 'id' 和 'express_id' 两种字段名
        express_id = data.get('express_id') or data.get('id')
        
        # 解析状态（支持字符串和 Status 枚举）
        status_value = data.get('status', Status.PENDING.value)
        if isinstance(status_value, Status):
            status = status_value
        else:
            try:
                status = Status(status_value)
            except ValueError:
                status = Status.PENDING
        
        return cls(
            express_id=express_id,
            express_number=data.get('express_number', ''),
            recipient_name=data.get('recipient_name', ''),
            recipient_phone=data.get('recipient_phone', ''),
            pickup_code=data.get('pickup_code', ''),
            status=status,
            arrival_time=arrival_time,
            pickup_time=pickup_time,
            cabinet_number=data.get('cabinet_number', ''),
            operator=data.get('operator', ''),
            notes=data.get('notes', '')
        )
    
    def __str__(self):
        """字符串表示"""
        return f"快递单号: {self.express_number}, 收件人: {self.recipient_name}, 状态: {self.status.value}"
