from datetime import datetime
from typing import List, Optional, Dict
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import DBManager, Express, Status

class LostHandler:
    """遗失处理类"""
    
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
        self._initialized = True
    
    def report_lost(self, express_id: int, operator: str = '', 
                    reason: str = '', compensation: float = 0.0) -> Express:
        """
        报告快递遗失
        
        参数:
            express_id: 快递ID
            operator: 操作员
            reason: 遗失原因
            compensation: 赔偿金额
            
        返回:
            更新后的快递对象
        """
        express = self.db_manager.get_express_by_id(express_id)
        
        if not express:
            raise Exception(f'快递ID {express_id} 不存在')
        
        if express.status == Status.LOST:
            raise Exception(f'快递单号 {express.express_number} 已标记为遗失')
        
        if express.status == Status.PICKED:
            raise Exception(f'快递单号 {express.express_number} 已被取走，无法标记为遗失')
        
        # 构建备注信息
        notes = f"遗失时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        if reason:
            notes += f"\n遗失原因: {reason}"
        if compensation > 0:
            notes += f"\n赔偿金额: ¥{compensation}"
        if express.notes:
            notes = f"{express.notes}\n{notes}"
        
        # 标记为遗失
        success = self.db_manager.mark_as_lost(express_id, operator, notes)
        
        if not success:
            raise Exception(f'标记快递遗失失败')
        
        # 重新获取更新后的快递信息
        return self.db_manager.get_express_by_id(express_id)
    
    def report_lost_by_number(self, express_number: str, operator: str = '',
                               reason: str = '', compensation: float = 0.0) -> Express:
        """
        通过快递单号报告遗失
        
        参数:
            express_number: 快递单号
            operator: 操作员
            reason: 遗失原因
            compensation: 赔偿金额
            
        返回:
            更新后的快递对象
        """
        express = self.db_manager.get_express_by_number(express_number)
        
        if not express:
            raise Exception(f'快递单号 {express_number} 不存在')
        
        return self.report_lost(express.express_id, operator, reason, compensation)
    
    def get_lost_express(self) -> List[Express]:
        """
        获取所有遗失的快递
        
        返回:
            遗失快递列表
        """
        return self.db_manager.get_all_express(Status.LOST)
    
    def search_lost_express(self, keyword: str) -> List[Express]:
        """
        搜索遗失的快递
        
        参数:
            keyword: 搜索关键词（快递单号、收件人姓名、电话）
            
        返回:
            匹配的遗失快递列表
        """
        all_lost = self.get_lost_express()
        
        # 在遗失快递中搜索
        matched = []
        keyword_lower = keyword.lower()
        
        for express in all_lost:
            if (keyword_lower in express.express_number.lower() or
                keyword_lower in express.recipient_name.lower() or
                keyword_lower in express.recipient_phone):
                matched.append(express)
        
        return matched
    
    def update_lost_record(self, express_id: int, operator: str = '',
                           new_reason: str = '', new_compensation: float = None) -> Express:
        """
        更新遗失记录信息
        
        参数:
            express_id: 快递ID
            operator: 操作员
            new_reason: 新的遗失原因
            new_compensation: 新的赔偿金额
            
        返回:
            更新后的快递对象
        """
        express = self.db_manager.get_express_by_id(express_id)
        
        if not express:
            raise Exception(f'快递ID {express_id} 不存在')
        
        if express.status != Status.LOST:
            raise Exception(f'快递单号 {express.express_number} 不是遗失状态')
        
        # 构建更新后的备注
        notes = express.notes or ''
        update_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        
        updates = []
        if new_reason:
            updates.append(f"更新原因: {new_reason}")
        if new_compensation is not None:
            updates.append(f"更新赔偿金额: ¥{new_compensation}")
        
        if updates:
            notes += f"\n[{update_time} 更新记录 - 操作员: {operator}] " + "; ".join(updates)
            express.notes = notes
        
        # 更新快递信息
        success = self.db_manager.update_express(express)
        
        if not success:
            raise Exception(f'更新遗失记录失败')
        
        return self.db_manager.get_express_by_id(express_id)
    
    def get_lost_statistics(self) -> Dict:
        """
        获取遗失统计信息
        
        返回:
            统计信息字典
        """
        lost_express = self.get_lost_express()
        
        # 计算统计数据
        total_lost = len(lost_express)
        
        # 按时间分组（近7天、近30天、更早）
        from datetime import timedelta
        now = datetime.now()
        
        last_7_days = 0
        last_30_days = 0
        earlier = 0
        
        for express in lost_express:
            # 从备注中提取遗失时间
            # 备注格式: "遗失时间: 2026-04-29 10:30:00\n遗失原因: ..."
            lost_time = None
            if express.notes:
                for line in express.notes.split('\n'):
                    if line.startswith('遗失时间:'):
                        time_str = line.replace('遗失时间:', '').strip()
                        try:
                            lost_time = datetime.strptime(time_str, '%Y-%m-%d %H:%M:%S')
                            break
                        except:
                            pass
            
            # 如果没有找到遗失时间，使用入库时间
            if not lost_time:
                if isinstance(express.arrival_time, str):
                    try:
                        lost_time = datetime.strptime(express.arrival_time, '%Y-%m-%d %H:%M:%S')
                    except:
                        lost_time = now
                else:
                    lost_time = express.arrival_time or now
            
            days_ago = (now - lost_time).days
            
            if days_ago <= 7:
                last_7_days += 1
            elif days_ago <= 30:
                last_30_days += 1
            else:
                earlier += 1
        
        return {
            'total_lost': total_lost,
            'last_7_days': last_7_days,
            'last_30_days': last_30_days,
            'earlier': earlier,
            'lost_list': [express.to_dict() for express in lost_express]
        }
    
    def resolve_lost(self, express_id: int, resolution: str, operator: str = '') -> Express:
        """
        处理遗失案件（结案）
        
        参数:
            express_id: 快递ID
            resolution: 处理结果描述
            operator: 操作员
            
        返回:
            更新后的快递对象
        """
        express = self.db_manager.get_express_by_id(express_id)
        
        if not express:
            raise Exception(f'快递ID {express_id} 不存在')
        
        if express.status != Status.LOST:
            raise Exception(f'快递单号 {express.express_number} 不是遗失状态')
        
        # 更新备注
        update_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        resolution_note = f"\n[{update_time} 结案处理 - 操作员: {operator}] 处理结果: {resolution}"
        
        express.notes = (express.notes or '') + resolution_note
        
        # 更新快递信息
        success = self.db_manager.update_express(express)
        
        if not success:
            raise Exception(f'处理遗失案件失败')
        
        return self.db_manager.get_express_by_id(express_id)
