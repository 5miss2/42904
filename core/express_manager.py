from datetime import datetime
from typing import List, Optional
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import DBManager, Express, Status
from .pickup_code_generator import PickupCodeGenerator
import config

class ExpressManager:
    """快递管理类"""
    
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
        self.code_generator = PickupCodeGenerator()
        self._initialized = True
    
    def register_express(self, express_number: str, recipient_name: str, 
                         recipient_phone: str, cabinet_number: str = '',
                         operator: str = '', notes: str = '') -> Express:
        """
        快递入库登记
        
        参数:
            express_number: 快递单号
            recipient_name: 收件人姓名
            recipient_phone: 收件人电话
            cabinet_number: 柜号
            operator: 操作员
            notes: 备注
            
        返回:
            登记后的快递对象
        """
        # 检查快递是否已存在
        existing_express = self.db_manager.get_express_by_number(express_number)
        if existing_express:
            if existing_express.status == Status.PENDING:
                raise Exception(f'快递单号 {express_number} 已入库，状态为待取件')
            elif existing_express.status == Status.PICKED:
                raise Exception(f'快递单号 {express_number} 已被取走')
            else:
                raise Exception(f'快递单号 {express_number} 已存在，状态为 {existing_express.status.value}')
        
        # 生成取件码
        pickup_code = self.code_generator.generate_code()
        
        # 创建快递对象
        express = Express(
            express_number=express_number,
            recipient_name=recipient_name,
            recipient_phone=recipient_phone,
            pickup_code=pickup_code,
            status=Status.PENDING,
            arrival_time=datetime.now(),
            cabinet_number=cabinet_number,
            operator=operator,
            notes=notes
        )
        
        # 保存到数据库
        express.express_id = self.db_manager.add_express(express)
        
        return express
    
    def batch_register_express(self, express_list: List[dict]) -> List[Express]:
        """
        批量快递入库登记
        
        参数:
            express_list: 快递信息列表，每个元素为字典，包含：
                - express_number: 快递单号
                - recipient_name: 收件人姓名
                - recipient_phone: 收件人电话
                - cabinet_number: 柜号（可选）
                - operator: 操作员（可选）
                - notes: 备注（可选）
                
        返回:
            登记成功的快递对象列表
        """
        registered_express = []
        failed_express = []
        
        for express_info in express_list:
            try:
                express = self.register_express(
                    express_number=express_info.get('express_number', ''),
                    recipient_name=express_info.get('recipient_name', ''),
                    recipient_phone=express_info.get('recipient_phone', ''),
                    cabinet_number=express_info.get('cabinet_number', ''),
                    operator=express_info.get('operator', ''),
                    notes=express_info.get('notes', '')
                )
                registered_express.append(express)
            except Exception as e:
                failed_express.append({
                    'express_number': express_info.get('express_number', ''),
                    'error': str(e)
                })
        
        if failed_express:
            # 记录失败的快递信息，但不抛出异常
            print(f'批量入库完成，成功 {len(registered_express)} 件，失败 {len(failed_express)} 件')
        
        return registered_express
    
    def pickup_by_code(self, pickup_code: str, operator: str = '') -> Express:
        """
        通过取件码取件
        
        参数:
            pickup_code: 取件码
            operator: 操作员
            
        返回:
            取件后的快递对象
        """
        # 查找待取件的快递
        express = self.db_manager.get_express_by_pickup_code(pickup_code)
        
        if not express:
            raise Exception(f'取件码 {pickup_code} 无效或对应的快递已被取走')
        
        # 执行取件操作
        success = self.db_manager.pickup_express(express.express_id, operator)
        
        if not success:
            raise Exception(f'取件失败，请检查快递状态')
        
        # 重新获取更新后的快递信息
        return self.db_manager.get_express_by_id(express.express_id)
    
    def pickup_by_number(self, express_number: str, operator: str = '') -> Express:
        """
        通过快递单号取件
        
        参数:
            express_number: 快递单号
            operator: 操作员
            
        返回:
            取件后的快递对象
        """
        # 查找快递
        express = self.db_manager.get_express_by_number(express_number)
        
        if not express:
            raise Exception(f'快递单号 {express_number} 不存在')
        
        if express.status != Status.PENDING:
            raise Exception(f'快递状态为 {express.status.value}，无法取件')
        
        # 执行取件操作
        success = self.db_manager.pickup_express(express.express_id, operator)
        
        if not success:
            raise Exception(f'取件失败，请检查快递状态')
        
        # 重新获取更新后的快递信息
        return self.db_manager.get_express_by_id(express.express_id)
    
    def batch_pickup(self, pickup_codes: List[str], operator: str = '') -> List[Express]:
        """
        批量取件
        
        参数:
            pickup_codes: 取件码列表
            operator: 操作员
            
        返回:
            取件成功的快递对象列表
        """
        picked_express = []
        failed_codes = []
        
        for code in pickup_codes:
            try:
                express = self.pickup_by_code(code, operator)
                picked_express.append(express)
            except Exception as e:
                failed_codes.append({
                    'pickup_code': code,
                    'error': str(e)
                })
        
        if failed_codes:
            print(f'批量取件完成，成功 {len(picked_express)} 件，失败 {len(failed_codes)} 件')
        
        return picked_express
    
    def search_express(self, keyword: str) -> List[Express]:
        """
        搜索快递
        
        参数:
            keyword: 搜索关键词（快递单号、收件人姓名、电话）
            
        返回:
            匹配的快递列表
        """
        return self.db_manager.search_express(keyword)
    
    def get_express_by_id(self, express_id: int) -> Optional[Express]:
        """
        根据ID获取快递信息
        
        参数:
            express_id: 快递ID
            
        返回:
            快递对象，如果不存在则返回None
        """
        return self.db_manager.get_express_by_id(express_id)
    
    def get_pending_express(self) -> List[Express]:
        """
        获取所有待取件的快递
        
        返回:
            待取件快递列表
        """
        return self.db_manager.get_all_express(Status.PENDING)
    
    def get_picked_express(self) -> List[Express]:
        """
        获取所有已取件的快递
        
        返回:
            已取件快递列表
        """
        return self.db_manager.get_all_express(Status.PICKED)
    
    def get_all_express(self) -> List[Express]:
        """
        获取所有快递
        
        返回:
            所有快递列表
        """
        return self.db_manager.get_all_express()
    
    def update_express_info(self, express_id: int, **kwargs) -> bool:
        """
        更新快递信息
        
        参数:
            express_id: 快递ID
            **kwargs: 要更新的字段，如：
                - recipient_name: 收件人姓名
                - recipient_phone: 收件人电话
                - cabinet_number: 柜号
                - notes: 备注
                
        返回:
            是否更新成功
        """
        express = self.db_manager.get_express_by_id(express_id)
        
        if not express:
            raise Exception(f'快递ID {express_id} 不存在')
        
        # 更新可编辑字段
        if 'recipient_name' in kwargs:
            express.recipient_name = kwargs['recipient_name']
        if 'recipient_phone' in kwargs:
            express.recipient_phone = kwargs['recipient_phone']
        if 'cabinet_number' in kwargs:
            express.cabinet_number = kwargs['cabinet_number']
        if 'notes' in kwargs:
            express.notes = kwargs['notes']
        
        return self.db_manager.update_express(express)
