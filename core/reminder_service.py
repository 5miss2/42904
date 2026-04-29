from datetime import datetime, timedelta
from typing import List, Dict
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import DBManager, Express, Status
import config

class ReminderService:
    """逾期提醒服务"""
    
    _instance = None
    
    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """初始化"""
        if self._initialized:
            return
        
        self.db_manager = DBManager()
        self.overdue_days = config.OVERDUE['days']
        self._initialized = True
    
    def check_overdue_express(self) -> List[Express]:
        """
        检查所有逾期的快递
        
        返回:
            逾期快递列表
        """
        return self.db_manager.get_overdue_express(self.overdue_days)
    
    def mark_as_overdue(self, express_id: int, operator: str = '') -> bool:
        """
        标记快递为逾期状态
        
        参数:
            express_id: 快递ID
            operator: 操作员
            
        返回:
            是否操作成功
        """
        express = self.db_manager.get_express_by_id(express_id)
        
        if not express:
            raise Exception(f'快递ID {express_id} 不存在')
        
        if express.status != Status.PENDING:
            raise Exception(f'快递状态为 {express.status.value}，无法标记为逾期')
        
        return self.db_manager.mark_as_overdue(express_id, operator)
    
    def batch_mark_overdue(self, operator: str = '') -> List[Express]:
        """
        批量标记所有逾期快递
        
        参数:
            operator: 操作员
            
        返回:
            被标记为逾期的快递列表
        """
        overdue_express = self.check_overdue_express()
        marked_express = []
        
        for express in overdue_express:
            try:
                if self.mark_as_overdue(express.express_id, operator):
                    # 重新获取更新后的快递信息
                    updated_express = self.db_manager.get_express_by_id(express.express_id)
                    marked_express.append(updated_express)
            except Exception as e:
                print(f'标记快递 {express.express_number} 逾期失败: {e}')
        
        return marked_express
    
    def get_overdue_statistics(self) -> Dict:
        """
        获取逾期统计信息
        
        返回:
            统计信息字典
        """
        # 获取所有逾期快递
        overdue_express = self.db_manager.get_all_express(Status.OVERDUE)
        
        # 按逾期天数分组
        from collections import defaultdict
        overdue_by_days = defaultdict(int)
        
        for express in overdue_express:
            if express.arrival_time:
                if isinstance(express.arrival_time, str):
                    arrival_time = datetime.strptime(express.arrival_time, '%Y-%m-%d %H:%M:%S')
                else:
                    arrival_time = express.arrival_time
                
                days_overdue = (datetime.now() - arrival_time).days
                overdue_by_days[days_overdue] += 1
        
        return {
            'total_overdue': len(overdue_express),
            'overdue_by_days': dict(overdue_by_days),
            'overdue_list': [express.to_dict() for express in overdue_express]
        }
    
    def get_reminder_list(self) -> List[Dict]:
        """
        获取需要提醒的快递列表
        
        返回:
            需要提醒的快递信息列表
        """
        # 获取即将逾期和已经逾期的快递
        pending_express = self.db_manager.get_all_express(Status.PENDING)
        overdue_express = self.db_manager.get_all_express(Status.OVERDUE)
        
        reminder_list = []
        
        # 检查即将逾期的快递（距离逾期还有1天）
        for express in pending_express:
            if express.arrival_time:
                if isinstance(express.arrival_time, str):
                    arrival_time = datetime.strptime(express.arrival_time, '%Y-%m-%d %H:%M:%S')
                else:
                    arrival_time = express.arrival_time
                
                days_since_arrival = (datetime.now() - arrival_time).days
                days_until_overdue = self.overdue_days - days_since_arrival
                
                if 0 <= days_until_overdue <= 1:
                    reminder_list.append({
                        'express_id': express.express_id,
                        'express_number': express.express_number,
                        'recipient_name': express.recipient_name,
                        'recipient_phone': express.recipient_phone,
                        'pickup_code': express.pickup_code,
                        'status': express.status.value,
                        'arrival_time': express.arrival_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.arrival_time, datetime) else express.arrival_time,
                        'days_until_overdue': days_until_overdue,
                        'reminder_type': '即将逾期' if days_until_overdue > 0 else '今日逾期'
                    })
        
        # 添加已经逾期的快递
        for express in overdue_express:
            if express.arrival_time:
                if isinstance(express.arrival_time, str):
                    arrival_time = datetime.strptime(express.arrival_time, '%Y-%m-%d %H:%M:%S')
                else:
                    arrival_time = express.arrival_time
                
                days_overdue = (datetime.now() - arrival_time).days
                
                reminder_list.append({
                    'express_id': express.express_id,
                    'express_number': express.express_number,
                    'recipient_name': express.recipient_name,
                    'recipient_phone': express.recipient_phone,
                    'pickup_code': express.pickup_code,
                    'status': express.status.value,
                    'arrival_time': express.arrival_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.arrival_time, datetime) else express.arrival_time,
                    'days_overdue': days_overdue,
                    'reminder_type': '已逾期'
                })
        
        return reminder_list
    
    def generate_reminder_message(self, express_info: Dict) -> str:
        """
        生成提醒短信内容
        
        参数:
            express_info: 快递信息字典
            
        返回:
            提醒短信内容
        """
        if express_info['reminder_type'] == '即将逾期':
            return f"【快递提醒】尊敬的{express_info['recipient_name']}，您的快递{express_info['express_number']}即将逾期，请尽快凭取件码{express_info['pickup_code']}前来取件。"
        elif express_info['reminder_type'] == '今日逾期':
            return f"【快递提醒】尊敬的{express_info['recipient_name']}，您的快递{express_info['express_number']}今日逾期，请尽快凭取件码{express_info['pickup_code']}前来取件，逾期将产生额外费用。"
        else:  # 已逾期
            return f"【快递逾期提醒】尊敬的{express_info['recipient_name']}，您的快递{express_info['express_number']}已逾期{express_info['days_overdue']}天，请尽快凭取件码{express_info['pickup_code']}前来取件，逾期费用将累计计算。"
