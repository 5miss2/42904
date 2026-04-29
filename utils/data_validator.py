#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据验证工具模块
用于验证快递入库登记时的各种数据格式
"""

import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass

@dataclass
class ValidationResult:
    """验证结果"""
    is_valid: bool
    error_message: str = ''
    warnings: List[str] = None
    
    def __post_init__(self):
        if self.warnings is None:
            self.warnings = []
    
    def add_warning(self, warning: str):
        """添加警告"""
        self.warnings.append(warning)


class DataValidator:
    """数据验证器"""
    
    # 快递公司单号规则
    EXPRESS_COMPANIES = {
        'SF': {
            'name': '顺丰速运',
            'patterns': [
                r'^SF\d{12}$',  # SF+12位数字
                r'^SF\d{13}$',  # SF+13位数字
                r'^0\d{11}$',    # 0开头的12位数字（顺丰国际）
            ]
        },
        'YT': {
            'name': '圆通速递',
            'patterns': [
                r'^YT\d+$',      # YT开头
                r'^8\d{12}$',    # 8开头13位
                r'^G\d{12}$',    # G开头13位
            ]
        },
        'ZT': {
            'name': '中通快递',
            'patterns': [
                r'^ZT\d+$',      # ZT开头
                r'^7\d{11}$',    # 7开头12位
                r'^7\d{12}$',    # 7开头13位
                r'^7\d{13}$',    # 7开头14位
            ]
        },
        'YD': {
            'name': '韵达快递',
            'patterns': [
                r'^YD\d+$',      # YD开头
                r'^1\d{12}$',    # 1开头13位
                r'^3\d{12}$',    # 3开头13位
                r'^4\d{12}$',    # 4开头13位
            ]
        },
        'EMS': {
            'name': 'EMS',
            'patterns': [
                r'^1\d{12}$',    # 1开头13位
                r'^9\d{12}$',    # 9开头13位
                r'^9\d{13}$',    # 9开头14位
                r'^E[A-Z]\d{9}[A-Z]{2}$',  # 标准EMS格式
            ]
        },
        'JD': {
            'name': '京东物流',
            'patterns': [
                r'^JD\d+$',      # JD开头
                r'^JDX\d+$',     # JDX开头
                r'^0\d{12}$',    # 0开头13位
            ]
        },
        'DB': {
            'name': '德邦快递',
            'patterns': [
                r'^DB\d+$',      # DB开头
                r'^DBD\d+$',     # DBD开头
                r'^5\d{11}$',    # 5开头12位
                r'^5\d{12}$',    # 5开头13位
            ]
        },
        'HTKY': {
            'name': '百世快递',
            'patterns': [
                r'^HT\d+$',      # HT开头
                r'^5\d{11}$',    # 5开头12位
                r'^5\d{12}$',    # 5开头13位
                r'^7\d{11}$',    # 7开头12位
            ]
        },
        'SFWL': {
            'name': '顺丰冷运',
            'patterns': [
                r'^SFWL\d+$',    # SFWL开头
            ]
        },
    }
    
    # 手机号正则（支持中国手机号）
    PHONE_PATTERN = re.compile(r'^1[3-9]\d{9}$')
    
    # 固定电话正则（支持区号+号码）
    TEL_PATTERN = re.compile(r'^0\d{2,3}-?\d{7,8}$')
    
    # 柜号格式规则
    CABINET_PATTERNS = [
        re.compile(r'^[A-Z]-?\d{1,3}$', re.IGNORECASE),  # A-01, A01, a-01
        re.compile(r'^[A-Z]{1,2}-?\d{1,3}$', re.IGNORECASE),  # AA-01, AA01
        re.compile(r'^\d{1,2}-?\d{1,3}$'),  # 1-01, 101
    ]
    
    # 姓名最小和最大长度
    NAME_MIN_LENGTH = 2
    NAME_MAX_LENGTH = 50
    
    # 快递单号最小和最大长度
    EXPRESS_NUMBER_MIN_LENGTH = 8
    EXPRESS_NUMBER_MAX_LENGTH = 30
    
    @classmethod
    def validate_express_number(cls, express_number: str) -> ValidationResult:
        """
        验证快递单号
        
        参数:
            express_number: 快递单号
            
        返回:
            ValidationResult 对象
        """
        if not express_number or not express_number.strip():
            return ValidationResult(
                is_valid=False,
                error_message='快递单号不能为空'
            )
        
        express_number = express_number.strip()
        
        # 检查长度
        if len(express_number) < cls.EXPRESS_NUMBER_MIN_LENGTH:
            return ValidationResult(
                is_valid=False,
                error_message=f'快递单号长度不能小于 {cls.EXPRESS_NUMBER_MIN_LENGTH} 位'
            )
        
        if len(express_number) > cls.EXPRESS_NUMBER_MAX_LENGTH:
            return ValidationResult(
                is_valid=False,
                error_message=f'快递单号长度不能超过 {cls.EXPRESS_NUMBER_MAX_LENGTH} 位'
            )
        
        # 检查是否包含特殊字符（允许字母、数字、横杠、下划线）
        if not re.match(r'^[a-zA-Z0-9_-]+$', express_number):
            return ValidationResult(
                is_valid=False,
                error_message='快递单号只能包含字母、数字、横杠和下划线'
            )
        
        # 识别快递公司（用于警告）
        company = cls.identify_express_company(express_number)
        warnings = []
        
        if not company:
            warnings.append('未能识别快递公司，请确认单号是否正确')
        
        return ValidationResult(
            is_valid=True,
            warnings=warnings
        )
    
    @classmethod
    def validate_recipient_name(cls, name: str) -> ValidationResult:
        """
        验证收件人姓名
        
        参数:
            name: 收件人姓名
            
        返回:
            ValidationResult 对象
        """
        if not name or not name.strip():
            return ValidationResult(
                is_valid=False,
                error_message='收件人姓名不能为空'
            )
        
        name = name.strip()
        
        # 检查长度
        if len(name) < cls.NAME_MIN_LENGTH:
            return ValidationResult(
                is_valid=False,
                error_message=f'收件人姓名长度不能小于 {cls.NAME_MIN_LENGTH} 个字符'
            )
        
        if len(name) > cls.NAME_MAX_LENGTH:
            return ValidationResult(
                is_valid=False,
                error_message=f'收件人姓名长度不能超过 {cls.NAME_MAX_LENGTH} 个字符'
            )
        
        # 检查是否包含特殊字符（允许中文、英文、数字、空格、点号）
        # 中文 Unicode 范围：\u4e00-\u9fff
        if not re.match(r'^[\u4e00-\u9fa5a-zA-Z0-9\s·.]+$', name):
            warnings = ['收件人姓名包含特殊字符，请确认是否正确']
        else:
            warnings = []
        
        return ValidationResult(
            is_valid=True,
            warnings=warnings
        )
    
    @classmethod
    def validate_phone(cls, phone: str) -> ValidationResult:
        """
        验证联系电话（支持手机号和固定电话）
        
        参数:
            phone: 联系电话
            
        返回:
            ValidationResult 对象
        """
        if not phone or not phone.strip():
            return ValidationResult(
                is_valid=False,
                error_message='联系电话不能为空'
            )
        
        phone = phone.strip()
        
        # 移除可能的空格和横杠
        cleaned_phone = re.sub(r'[\s-]', '', phone)
        
        # 检查是否为手机号
        if cls.PHONE_PATTERN.match(cleaned_phone):
            return ValidationResult(is_valid=True)
        
        # 检查是否为固定电话
        if cls.TEL_PATTERN.match(phone):
            warnings = ['检测到固定电话号码，建议使用手机号以便发送取件提醒']
            return ValidationResult(
                is_valid=True,
                warnings=warnings
            )
        
        # 检查长度
        if len(cleaned_phone) < 7:
            return ValidationResult(
                is_valid=False,
                error_message='电话号码长度太短，请检查是否正确'
            )
        
        if len(cleaned_phone) > 15:
            return ValidationResult(
                is_valid=False,
                error_message='电话号码长度太长，请检查是否正确'
            )
        
        # 检查是否全为数字
        if not cleaned_phone.isdigit():
            return ValidationResult(
                is_valid=False,
                error_message='电话号码只能包含数字、横杠和空格'
            )
        
        # 格式不规范但可能有效，给出警告
        warnings = [
            '电话号码格式不规范，建议使用标准格式：'
            '手机号 13800138000 或固定电话 010-12345678'
        ]
        
        return ValidationResult(
            is_valid=True,
            warnings=warnings
        )
    
    @classmethod
    def validate_cabinet_number(cls, cabinet: str) -> ValidationResult:
        """
        验证柜号格式（可选字段）
        
        参数:
            cabinet: 柜号
            
        返回:
            ValidationResult 对象
        """
        if not cabinet or not cabinet.strip():
            # 柜号是可选的，空值也有效
            return ValidationResult(is_valid=True)
        
        cabinet = cabinet.strip()
        
        # 检查常见柜号格式
        for pattern in cls.CABINET_PATTERNS:
            if pattern.match(cabinet):
                return ValidationResult(is_valid=True)
        
        # 格式不规范但可能有效，给出警告
        warnings = [
            f'柜号格式 "{cabinet}" 不规范，建议使用标准格式如：A-01、1-01、AA-01'
        ]
        
        return ValidationResult(
            is_valid=True,
            warnings=warnings
        )
    
    @classmethod
    def validate_all(
        cls,
        express_number: str,
        recipient_name: str,
        recipient_phone: str,
        cabinet_number: str = ''
    ) -> Tuple[bool, List[str], List[str]]:
        """
        验证所有必填字段
        
        参数:
            express_number: 快递单号
            recipient_name: 收件人姓名
            recipient_phone: 联系电话
            cabinet_number: 柜号（可选）
            
        返回:
            (是否有效, 错误信息列表, 警告信息列表)
        """
        errors = []
        warnings = []
        
        # 验证快递单号
        result = cls.validate_express_number(express_number)
        if not result.is_valid:
            errors.append(f'快递单号：{result.error_message}')
        warnings.extend(result.warnings)
        
        # 验证收件人姓名
        result = cls.validate_recipient_name(recipient_name)
        if not result.is_valid:
            errors.append(f'收件人姓名：{result.error_message}')
        warnings.extend(result.warnings)
        
        # 验证联系电话
        result = cls.validate_phone(recipient_phone)
        if not result.is_valid:
            errors.append(f'联系电话：{result.error_message}')
        warnings.extend(result.warnings)
        
        # 验证柜号
        result = cls.validate_cabinet_number(cabinet_number)
        if not result.is_valid:
            errors.append(f'柜号：{result.error_message}')
        warnings.extend(result.warnings)
        
        return (len(errors) == 0, errors, warnings)
    
    @classmethod
    def identify_express_company(cls, express_number: str) -> Optional[Dict]:
        """
        根据快递单号识别快递公司
        
        参数:
            express_number: 快递单号
            
        返回:
            快递公司信息字典，包含 code 和 name；如果无法识别则返回 None
        """
        if not express_number:
            return None
        
        express_number = express_number.strip().upper()
        
        # 首先检查前缀匹配
        for code, info in cls.EXPRESS_COMPANIES.items():
            # 检查是否以公司代码开头
            if express_number.startswith(code):
                return {
                    'code': code,
                    'name': info['name']
                }
        
        # 然后检查正则匹配
        for code, info in cls.EXPRESS_COMPANIES.items():
            for pattern in info['patterns']:
                if re.match(pattern, express_number):
                    return {
                        'code': code,
                        'name': info['name']
                    }
        
        return None
    
    @classmethod
    def get_all_companies(cls) -> Dict[str, str]:
        """
        获取所有支持的快递公司列表
        
        返回:
            字典，key为公司代码，value为公司名称
        """
        return {code: info['name'] for code, info in cls.EXPRESS_COMPANIES.items()}
    
    @classmethod
    def normalize_phone(cls, phone: str) -> str:
        """
        标准化电话号码格式
        
        参数:
            phone: 原始电话号码
            
        返回:
            标准化后的电话号码
        """
        if not phone:
            return ''
        
        # 移除所有非数字字符
        cleaned = re.sub(r'[^\d]', '', phone)
        
        # 如果是手机号且长度为11位，保持原样
        if len(cleaned) == 11 and cleaned.startswith('1'):
            return cleaned
        
        # 如果是固定电话，尝试恢复格式
        if len(cleaned) >= 10 and len(cleaned) <= 12:
            # 尝试识别区号
            if cleaned.startswith('0'):
                if len(cleaned) == 11:  # 010-12345678 (3位区号)
                    return f'{cleaned[:3]}-{cleaned[3:]}'
                elif len(cleaned) == 12:  # 0571-12345678 (4位区号)
                    return f'{cleaned[:4]}-{cleaned[4:]}'
        
        return cleaned
    
    @classmethod
    def normalize_express_number(cls, express_number: str) -> str:
        """
        标准化快递单号格式
        
        参数:
            express_number: 原始快递单号
            
        返回:
            标准化后的快递单号（大写、去除空格）
        """
        if not express_number:
            return ''
        
        # 去除空格和横杠，转换为大写
        normalized = re.sub(r'[\s-]', '', express_number).upper()
        
        return normalized
