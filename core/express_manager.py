from datetime import datetime, timedelta
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass, field
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import DBManager, Express, Status
from .pickup_code_generator import PickupCodeGenerator
from utils import DataValidator, ValidationResult
import config

@dataclass
class RegistrationResult:
    """入库登记结果"""
    express: Optional[Express] = None
    is_success: bool = False
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    express_company: Optional[Dict] = None

@dataclass
class BatchRegistrationResult:
    """批量入库登记结果"""
    successful: List[Express] = field(default_factory=list)
    failed: List[Dict] = field(default_factory=list)
    validation_errors: List[Dict] = field(default_factory=list)
    total_count: int = 0
    
    @property
    def success_count(self) -> int:
        return len(self.successful)
    
    @property
    def failure_count(self) -> int:
        return len(self.failed) + len(self.validation_errors)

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
    
    def validate_registration_data(
        self,
        express_number: str,
        recipient_name: str,
        recipient_phone: str,
        cabinet_number: str = ''
    ) -> Tuple[bool, List[str], List[str], Optional[Dict]]:
        """
        验证入库登记数据
        
        参数:
            express_number: 快递单号
            recipient_name: 收件人姓名
            recipient_phone: 联系电话
            cabinet_number: 柜号
            
        返回:
            (是否有效, 错误列表, 警告列表, 快递公司信息)
        """
        # 标准化输入数据
        normalized_express_number = DataValidator.normalize_express_number(express_number)
        normalized_phone = DataValidator.normalize_phone(recipient_phone)
        
        # 执行数据验证
        is_valid, errors, warnings = DataValidator.validate_all(
            normalized_express_number,
            recipient_name,
            normalized_phone,
            cabinet_number
        )
        
        # 识别快递公司
        express_company = DataValidator.identify_express_company(normalized_express_number)
        
        if express_company:
            warnings.insert(0, f'识别快递公司：{express_company["name"]}')
        
        return is_valid, errors, warnings, express_company
    
    def register_express(self, express_number: str, recipient_name: str, 
                         recipient_phone: str, cabinet_number: str = '',
                         operator: str = '', notes: str = '',
                         validate_only: bool = False) -> RegistrationResult:
        """
        快递入库登记（增强版）
        
        参数:
            express_number: 快递单号
            recipient_name: 收件人姓名
            recipient_phone: 联系电话
            cabinet_number: 柜号
            operator: 操作员
            notes: 备注
            validate_only: 是否仅验证数据而不实际入库
            
        返回:
            RegistrationResult 对象，包含登记结果、错误和警告信息
        """
        result = RegistrationResult()
        
        # 标准化输入
        normalized_express_number = DataValidator.normalize_express_number(express_number)
        normalized_phone = DataValidator.normalize_phone(recipient_phone)
        
        # 数据验证
        is_valid, errors, warnings, express_company = self.validate_registration_data(
            normalized_express_number,
            recipient_name,
            normalized_phone,
            cabinet_number
        )
        
        result.errors = errors
        result.warnings = warnings
        result.express_company = express_company
        
        if not is_valid:
            result.is_success = False
            return result
        
        # 如果仅验证，返回验证结果
        if validate_only:
            result.is_success = True
            return result
        
        # 检查快递是否已存在
        existing_express = self.db_manager.get_express_by_number(normalized_express_number)
        if existing_express:
            if existing_express.status == Status.PENDING:
                result.errors.append(f'快递单号 {normalized_express_number} 已入库，状态为待取件')
            elif existing_express.status == Status.PICKED:
                result.errors.append(f'快递单号 {normalized_express_number} 已被取走')
            else:
                result.errors.append(f'快递单号 {normalized_express_number} 已存在，状态为 {existing_express.status.value}')
            
            result.is_success = False
            return result
        
        # 生成取件码
        pickup_code = self.code_generator.generate_code()
        
        # 构建备注信息（包含快递公司信息）
        full_notes = notes
        if express_company:
            company_info = f'快递公司：{express_company["name"]} ({express_company["code"]})'
            if full_notes:
                full_notes = f'{company_info}\n{full_notes}'
            else:
                full_notes = company_info
        
        # 创建快递对象
        express = Express(
            express_number=normalized_express_number,
            recipient_name=recipient_name,
            recipient_phone=normalized_phone,
            pickup_code=pickup_code,
            status=Status.PENDING,
            arrival_time=datetime.now(),
            cabinet_number=cabinet_number,
            operator=operator,
            notes=full_notes
        )
        
        # 保存到数据库
        try:
            express.express_id = self.db_manager.add_express(express)
            result.express = express
            result.is_success = True
            
            # 添加成功提示到警告列表
            result.warnings.append(f'取件码已生成：{pickup_code}')
            
        except Exception as e:
            result.errors.append(f'数据库保存失败：{str(e)}')
            result.is_success = False
        
        return result
    
    def batch_register_express(
        self, 
        express_list: List[dict],
        pre_validate: bool = True,
        stop_on_error: bool = False
    ) -> BatchRegistrationResult:
        """
        批量快递入库登记（增强版）
        
        参数:
            express_list: 快递信息列表，每个元素为字典，包含：
                - express_number: 快递单号
                - recipient_name: 收件人姓名
                - recipient_phone: 收件人电话
                - cabinet_number: 柜号（可选）
                - operator: 操作员（可选）
                - notes: 备注（可选）
            pre_validate: 是否在入库前进行预验证
            stop_on_error: 遇到错误时是否停止
            
        返回:
            BatchRegistrationResult 对象
        """
        result = BatchRegistrationResult()
        result.total_count = len(express_list)
        
        # 预验证阶段
        if pre_validate:
            validation_passed = []
            validation_failed = []
            
            for i, express_info in enumerate(express_list):
                reg_result = self.register_express(
                    express_number=express_info.get('express_number', ''),
                    recipient_name=express_info.get('recipient_name', ''),
                    recipient_phone=express_info.get('recipient_phone', ''),
                    cabinet_number=express_info.get('cabinet_number', ''),
                    operator=express_info.get('operator', ''),
                    notes=express_info.get('notes', ''),
                    validate_only=True
                )
                
                if reg_result.is_success:
                    validation_passed.append((i, express_info, reg_result))
                else:
                    validation_failed.append({
                        'index': i,
                        'express_number': express_info.get('express_number', ''),
                        'errors': reg_result.errors,
                        'warnings': reg_result.warnings
                    })
            
            result.validation_errors = validation_failed
            
            # 如果需要停止在错误且有验证失败
            if stop_on_error and validation_failed:
                return result
            
            # 使用验证通过的数据进行实际入库
            process_list = validation_passed
        else:
            # 不进行预验证，直接处理
            process_list = [(i, info, None) for i, info in enumerate(express_list)]
        
        # 实际入库阶段
        for original_index, express_info, pre_result in process_list:
            try:
                reg_result = self.register_express(
                    express_number=express_info.get('express_number', ''),
                    recipient_name=express_info.get('recipient_name', ''),
                    recipient_phone=express_info.get('recipient_phone', ''),
                    cabinet_number=express_info.get('cabinet_number', ''),
                    operator=express_info.get('operator', ''),
                    notes=express_info.get('notes', ''),
                    validate_only=False
                )
                
                if reg_result.is_success:
                    result.successful.append(reg_result.express)
                else:
                    result.failed.append({
                        'index': original_index,
                        'express_number': express_info.get('express_number', ''),
                        'errors': reg_result.errors,
                        'warnings': reg_result.warnings
                    })
                    
                    if stop_on_error:
                        break
                        
            except Exception as e:
                result.failed.append({
                    'index': original_index,
                    'express_number': express_info.get('express_number', ''),
                    'errors': [f'处理异常：{str(e)}'],
                    'warnings': []
                })
                
                if stop_on_error:
                    break
        
        return result
    
    def validate_and_preview(
        self,
        express_number: str,
        recipient_name: str,
        recipient_phone: str,
        cabinet_number: str = ''
    ) -> Dict:
        """
        验证并预览入库信息（不实际入库）
        
        参数:
            express_number: 快递单号
            recipient_name: 收件人姓名
            recipient_phone: 联系电话
            cabinet_number: 柜号
            
        返回:
            包含验证结果和预览信息的字典
        """
        result = self.register_express(
            express_number=express_number,
            recipient_name=recipient_name,
            recipient_phone=recipient_phone,
            cabinet_number=cabinet_number,
            validate_only=True
        )
        
        # 生成预览的取件码（不检查数据库，仅用于显示）
        preview_code = self.code_generator.generate_preview_code()
        
        return {
            'is_valid': result.is_success,
            'errors': result.errors,
            'warnings': result.warnings,
            'express_company': result.express_company,
            'preview': {
                'express_number': DataValidator.normalize_express_number(express_number),
                'recipient_name': recipient_name,
                'recipient_phone': DataValidator.normalize_phone(recipient_phone),
                'cabinet_number': cabinet_number,
                'preview_pickup_code': preview_code,
                'estimated_arrival_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        }
    
    def get_registration_history(
        self,
        start_date: datetime = None,
        end_date: datetime = None,
        operator: str = None,
        limit: int = 100
    ) -> List[Express]:
        """
        获取入库历史记录
        
        参数:
            start_date: 开始日期
            end_date: 结束日期
            operator: 操作员筛选
            limit: 返回记录数量限制
            
        返回:
            快递记录列表
        """
        all_express = self.db_manager.get_all_express()
        
        # 筛选结果
        filtered = []
        for express in all_express:
            # 按操作员筛选
            if operator and express.operator != operator:
                continue
            
            # 按日期筛选
            if start_date or end_date:
                if express.arrival_time:
                    if isinstance(express.arrival_time, str):
                        arrival_time = datetime.strptime(express.arrival_time, '%Y-%m-%d %H:%M:%S')
                    else:
                        arrival_time = express.arrival_time
                    
                    if start_date and arrival_time < start_date:
                        continue
                    if end_date and arrival_time > end_date:
                        continue
            
            filtered.append(express)
        
        # 按时间降序排序并限制数量
        filtered.sort(key=lambda x: x.arrival_time if isinstance(x.arrival_time, datetime) else 
                      datetime.strptime(x.arrival_time, '%Y-%m-%d %H:%M:%S'), reverse=True)
        
        return filtered[:limit]
    
    def get_daily_registration_stats(self, date: datetime = None) -> Dict:
        """
        获取指定日期的入库统计
        
        参数:
            date: 日期，默认为今天
            
        返回:
            统计信息字典
        """
        if date is None:
            date = datetime.now()
        
        date_str = date.strftime('%Y-%m-%d')
        start_time = datetime.strptime(date_str, '%Y-%m-%d')
        end_time = start_time + timedelta(days=1)
        
        all_express = self.get_registration_history(
            start_date=start_time,
            end_date=end_time
        )
        
        # 按快递公司统计
        company_stats = {}
        for express in all_express:
            company = DataValidator.identify_express_company(express.express_number)
            if company:
                code = company['code']
                if code not in company_stats:
                    company_stats[code] = {
                        'name': company['name'],
                        'count': 0
                    }
                company_stats[code]['count'] += 1
            else:
                if 'OTHER' not in company_stats:
                    company_stats['OTHER'] = {
                        'name': '其他',
                        'count': 0
                    }
                company_stats['OTHER']['count'] += 1
        
        return {
            'date': date_str,
            'total_count': len(all_express),
            'by_company': company_stats,
            'express_list': [e.to_dict() for e in all_express]
        }
    
    # 保留原有方法以保持兼容性
    def pickup_by_code(self, pickup_code: str, operator: str = '') -> Express:
        """
        通过取件码取件
        
        参数:
            pickup_code: 取件码
            operator: 操作员
            
        返回:
            取件后的快递对象
        """
        # 标准化取件码
        normalized_code = pickup_code.strip().upper()
        
        # 查找待取件的快递
        express = self.db_manager.get_express_by_pickup_code(normalized_code)
        
        if not express:
            raise Exception(f'取件码 {normalized_code} 无效或对应的快递已被取走')
        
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
        # 标准化快递单号
        normalized_number = DataValidator.normalize_express_number(express_number)
        
        # 查找快递
        express = self.db_manager.get_express_by_number(normalized_number)
        
        if not express:
            raise Exception(f'快递单号 {normalized_number} 不存在')
        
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
    
    def get_express_by_number(self, express_number: str) -> Optional[Express]:
        """
        根据快递单号获取快递信息
        
        参数:
            express_number: 快递单号
            
        返回:
            快递对象，如果不存在则返回None
        """
        normalized_number = DataValidator.normalize_express_number(express_number)
        return self.db_manager.get_express_by_number(normalized_number)
    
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
        
        # 更新可编辑字段（带数据验证）
        if 'recipient_name' in kwargs:
            name = kwargs['recipient_name']
            result = DataValidator.validate_recipient_name(name)
            if not result.is_valid:
                raise Exception(f'收件人姓名验证失败：{result.error_message}')
            express.recipient_name = name
        
        if 'recipient_phone' in kwargs:
            phone = kwargs['recipient_phone']
            result = DataValidator.validate_phone(phone)
            if not result.is_valid:
                raise Exception(f'联系电话验证失败：{result.error_message}')
            express.recipient_phone = DataValidator.normalize_phone(phone)
        
        if 'cabinet_number' in kwargs:
            cabinet = kwargs['cabinet_number']
            result = DataValidator.validate_cabinet_number(cabinet)
            if not result.is_valid:
                raise Exception(f'柜号验证失败：{result.error_message}')
            express.cabinet_number = cabinet
        
        if 'notes' in kwargs:
            express.notes = kwargs['notes']
        
        return self.db_manager.update_express(express)
