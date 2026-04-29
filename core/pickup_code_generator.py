import random
import string
import time
from typing import Optional
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from database import DBManager, Status

class PickupCodeGenerator:
    """取件码生成器"""
    
    _instance = None
    
    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """初始化生成器"""
        if self._initialized:
            return
        
        self.code_length = config.PICKUP_CODE['length']
        self.available_chars = config.PICKUP_CODE['chars']
        self.db_manager = DBManager()
        self._initialized = True
    
    def generate_code(self) -> str:
        """
        生成唯一的取件码
        
        返回:
            唯一的取件码
        """
        max_attempts = 100
        attempts = 0
        
        while attempts < max_attempts:
            code = self._generate_random_code()
            
            # 检查取件码是否已存在于待取件的快递中
            existing_express = self.db_manager.get_express_by_pickup_code(code)
            
            if not existing_express:
                return code
            
            attempts += 1
        
        # 如果尝试多次都无法生成唯一码，尝试使用更长的码
        return self._generate_longer_code()
    
    def _generate_random_code(self) -> str:
        """
        生成随机取件码
        
        返回:
            随机取件码
        """
        return ''.join(random.choice(self.available_chars) for _ in range(self.code_length))
    
    def _generate_longer_code(self) -> str:
        """
        生成长度更长的取件码（当常规长度无法生成唯一码时）
        
        返回:
            更长的唯一取件码
        """
        longer_length = self.code_length + 2
        max_attempts = 100
        attempts = 0
        
        while attempts < max_attempts:
            code = ''.join(random.choice(self.available_chars) for _ in range(longer_length))
            existing_express = self.db_manager.get_express_by_pickup_code(code)
            
            if not existing_express:
                return code
            
            attempts += 1
        
        # 最后的 fallback，使用时间戳的一部分
        timestamp = str(int(time.time()))
        return timestamp[-self.code_length:]
    
    def validate_code(self, code: str) -> bool:
        """
        验证取件码格式是否正确
        
        参数:
            code: 取件码
            
        返回:
            是否有效
        """
        if not code or len(code) != self.code_length:
            return False
        
        for char in code:
            if char not in self.available_chars:
                return False
        
        return True
    
    def batch_generate_codes(self, count: int) -> list:
        """
        批量生成取件码
        
        参数:
            count: 生成数量
            
        返回:
            取件码列表
        """
        codes = []
        for _ in range(count):
            codes.append(self.generate_code())
        return codes
    
    def generate_preview_code(self) -> str:
        """
        生成预览用的取件码（不检查数据库唯一性，仅用于预览显示）
        
        返回:
            随机取件码（仅用于预览）
        """
        return self._generate_random_code()
