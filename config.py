# 快递代收系统配置文件

# 数据库配置
DATABASE = {
    'path': 'express_delivery.db',
    'name': 'ExpressDeliveryDB'
}

# 取件码配置
PICKUP_CODE = {
    'length': 6,
    'chars': '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
}

# 逾期配置
OVERDUE = {
    'days': 3,  # 超过3天未取件视为逾期
    'reminder_frequency': 1  # 每天提醒次数
}

# 统计配置
STATISTICS = {
    'default_period': 'week'  # 默认统计周期：week, month, year
}

# 系统配置
SYSTEM = {
    'name': '快递代收管理系统',
    'version': '1.0.0',
    'operator': '管理员'
}
