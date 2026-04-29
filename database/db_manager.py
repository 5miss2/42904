import sqlite3
import os
from datetime import datetime
from typing import List, Optional
from .models import Express, Status
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config

class DBManager:
    """数据库管理类"""
    
    _instance = None
    
    def __new__(cls):
        """单例模式"""
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        """初始化数据库连接"""
        if self._initialized:
            return
        
        self.db_path = config.DATABASE['path']
        self._create_tables()
        self._initialized = True
    
    def _get_connection(self):
        """获取数据库连接"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn
    
    def _create_tables(self):
        """创建数据库表"""
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 创建快递表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS express (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                express_number TEXT NOT NULL UNIQUE,
                recipient_name TEXT NOT NULL,
                recipient_phone TEXT NOT NULL,
                pickup_code TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT '待取件',
                arrival_time TEXT NOT NULL,
                pickup_time TEXT,
                cabinet_number TEXT,
                operator TEXT,
                notes TEXT
            )
        ''')
        
        # 创建统计记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS statistics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL UNIQUE,
                incoming_count INTEGER DEFAULT 0,
                outgoing_count INTEGER DEFAULT 0,
                overdue_count INTEGER DEFAULT 0,
                lost_count INTEGER DEFAULT 0
            )
        ''')
        
        # 创建操作日志表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS operation_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                express_id INTEGER,
                operation_type TEXT NOT NULL,
                operation_time TEXT NOT NULL,
                operator TEXT,
                details TEXT,
                FOREIGN KEY (express_id) REFERENCES express (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_express(self, express: Express) -> int:
        """
        添加快递信息
        
        参数:
            express: 快递对象
            
        返回:
            插入的快递ID
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO express 
                (express_number, recipient_name, recipient_phone, pickup_code, 
                 status, arrival_time, pickup_time, cabinet_number, operator, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                express.express_number,
                express.recipient_name,
                express.recipient_phone,
                express.pickup_code,
                express.status.value,
                express.arrival_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.arrival_time, datetime) else express.arrival_time,
                express.pickup_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.pickup_time, datetime) and express.pickup_time else None,
                express.cabinet_number,
                express.operator,
                express.notes
            ))
            
            express_id = cursor.lastrowid
            
            # 记录操作日志
            self._log_operation(conn, express_id, '入库', express.operator, f'快递单号: {express.express_number}')
            
            # 更新统计信息
            self._update_statistics(conn, 'incoming')
            
            conn.commit()
            return express_id
        except sqlite3.IntegrityError:
            conn.rollback()
            raise Exception(f'快递单号 {express.express_number} 已存在')
        finally:
            conn.close()
    
    def update_express(self, express: Express) -> bool:
        """
        更新快递信息
        
        参数:
            express: 快递对象
            
        返回:
            是否更新成功
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE express SET
                    express_number = ?,
                    recipient_name = ?,
                    recipient_phone = ?,
                    pickup_code = ?,
                    status = ?,
                    arrival_time = ?,
                    pickup_time = ?,
                    cabinet_number = ?,
                    operator = ?,
                    notes = ?
                WHERE id = ?
            ''', (
                express.express_number,
                express.recipient_name,
                express.recipient_phone,
                express.pickup_code,
                express.status.value,
                express.arrival_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.arrival_time, datetime) else express.arrival_time,
                express.pickup_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.pickup_time, datetime) and express.pickup_time else None,
                express.cabinet_number,
                express.operator,
                express.notes,
                express.express_id
            ))
            
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
    
    def get_express_by_id(self, express_id: int) -> Optional[Express]:
        """
        根据ID获取快递信息
        
        参数:
            express_id: 快递ID
            
        返回:
            快递对象，如果不存在则返回None
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM express WHERE id = ?', (express_id,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return Express.from_dict(dict(row))
        return None
    
    def get_express_by_number(self, express_number: str) -> Optional[Express]:
        """
        根据快递单号获取快递信息
        
        参数:
            express_number: 快递单号
            
        返回:
            快递对象，如果不存在则返回None
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM express WHERE express_number = ?', (express_number,))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return Express.from_dict(dict(row))
        return None
    
    def get_express_by_pickup_code(self, pickup_code: str) -> Optional[Express]:
        """
        根据取件码获取快递信息
        
        参数:
            pickup_code: 取件码
            
        返回:
            快递对象，如果不存在则返回None
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM express WHERE pickup_code = ? AND status = ?', 
                      (pickup_code, Status.PENDING.value))
        row = cursor.fetchone()
        conn.close()
        
        if row:
            return Express.from_dict(dict(row))
        return None
    
    def get_all_express(self, status: Optional[Status] = None) -> List[Express]:
        """
        获取所有快递信息
        
        参数:
            status: 可选的状态过滤
            
        返回:
            快递对象列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if status:
            cursor.execute('SELECT * FROM express WHERE status = ? ORDER BY arrival_time DESC', 
                          (status.value,))
        else:
            cursor.execute('SELECT * FROM express ORDER BY arrival_time DESC')
        
        rows = cursor.fetchall()
        conn.close()
        
        return [Express.from_dict(dict(row)) for row in rows]
    
    def search_express(self, keyword: str) -> List[Express]:
        """
        搜索快递信息
        
        参数:
            keyword: 搜索关键词（快递单号、收件人姓名、电话）
            
        返回:
            匹配的快递对象列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT * FROM express 
            WHERE express_number LIKE ? 
               OR recipient_name LIKE ? 
               OR recipient_phone LIKE ?
            ORDER BY arrival_time DESC
        ''', (f'%{keyword}%', f'%{keyword}%', f'%{keyword}%'))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [Express.from_dict(dict(row)) for row in rows]
    
    def pickup_express(self, express_id: int, operator: str = '') -> bool:
        """
        取件操作
        
        参数:
            express_id: 快递ID
            operator: 操作员
            
        返回:
            是否取件成功
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            # 检查快递状态
            cursor.execute('SELECT status FROM express WHERE id = ?', (express_id,))
            result = cursor.fetchone()
            
            if not result or result[0] != Status.PENDING.value:
                return False
            
            # 更新状态为已取件
            pickup_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            cursor.execute('''
                UPDATE express 
                SET status = ?, pickup_time = ?
                WHERE id = ?
            ''', (Status.PICKED.value, pickup_time, express_id))
            
            # 记录操作日志
            self._log_operation(conn, express_id, '取件', operator, f'取件时间: {pickup_time}')
            
            # 更新统计信息
            self._update_statistics(conn, 'outgoing')
            
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
    
    def mark_as_lost(self, express_id: int, operator: str = '', notes: str = '') -> bool:
        """
        标记为遗失
        
        参数:
            express_id: 快递ID
            operator: 操作员
            notes: 备注
            
        返回:
            是否操作成功
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE express 
                SET status = ?, notes = ?
                WHERE id = ?
            ''', (Status.LOST.value, notes, express_id))
            
            # 记录操作日志
            self._log_operation(conn, express_id, '遗失', operator, f'备注: {notes}')
            
            # 更新统计信息
            self._update_statistics(conn, 'lost')
            
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
    
    def mark_as_overdue(self, express_id: int, operator: str = '') -> bool:
        """
        标记为逾期
        
        参数:
            express_id: 快递ID
            operator: 操作员
            
        返回:
            是否操作成功
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE express 
                SET status = ?
                WHERE id = ?
            ''', (Status.OVERDUE.value, express_id))
            
            # 记录操作日志
            self._log_operation(conn, express_id, '逾期', operator, '系统自动标记逾期')
            
            # 更新统计信息
            self._update_statistics(conn, 'overdue')
            
            conn.commit()
            return cursor.rowcount > 0
        finally:
            conn.close()
    
    def get_overdue_express(self, days: int = 3) -> List[Express]:
        """
        获取逾期快递列表
        
        参数:
            days: 逾期天数
            
        返回:
            逾期快递列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        # 计算逾期时间点
        from datetime import timedelta
        cutoff_time = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d %H:%M:%S')
        
        cursor.execute('''
            SELECT * FROM express 
            WHERE status = ? AND arrival_time < ?
            ORDER BY arrival_time ASC
        ''', (Status.PENDING.value, cutoff_time))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [Express.from_dict(dict(row)) for row in rows]
    
    def _log_operation(self, conn, express_id: int, operation_type: str, operator: str, details: str):
        """
        记录操作日志（内部方法）
        
        参数:
            conn: 数据库连接
            express_id: 快递ID
            operation_type: 操作类型
            operator: 操作员
            details: 详情
        """
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO operation_logs 
            (express_id, operation_type, operation_time, operator, details)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            express_id,
            operation_type,
            datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            operator,
            details
        ))
    
    def _update_statistics(self, conn, operation_type: str):
        """
        更新统计信息（内部方法）
        
        参数:
            conn: 数据库连接
            operation_type: 操作类型
        """
        cursor = conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')
        
        # 检查今天的统计记录是否存在
        cursor.execute('SELECT id FROM statistics WHERE date = ?', (today,))
        result = cursor.fetchone()
        
        if result:
            # 更新现有记录
            if operation_type == 'incoming':
                cursor.execute('UPDATE statistics SET incoming_count = incoming_count + 1 WHERE date = ?', (today,))
            elif operation_type == 'outgoing':
                cursor.execute('UPDATE statistics SET outgoing_count = outgoing_count + 1 WHERE date = ?', (today,))
            elif operation_type == 'overdue':
                cursor.execute('UPDATE statistics SET overdue_count = overdue_count + 1 WHERE date = ?', (today,))
            elif operation_type == 'lost':
                cursor.execute('UPDATE statistics SET lost_count = lost_count + 1 WHERE date = ?', (today,))
        else:
            # 创建新记录
            cursor.execute('''
                INSERT INTO statistics (date, incoming_count, outgoing_count, overdue_count, lost_count)
                VALUES (?, 0, 0, 0, 0)
            ''', (today,))
            
            # 再次更新
            if operation_type == 'incoming':
                cursor.execute('UPDATE statistics SET incoming_count = incoming_count + 1 WHERE date = ?', (today,))
            elif operation_type == 'outgoing':
                cursor.execute('UPDATE statistics SET outgoing_count = outgoing_count + 1 WHERE date = ?', (today,))
    
    def get_statistics(self, start_date: str = None, end_date: str = None) -> dict:
        """
        获取统计信息
        
        参数:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        返回:
            统计数据字典
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        if start_date and end_date:
            cursor.execute('''
                SELECT 
                    SUM(incoming_count) as total_incoming,
                    SUM(outgoing_count) as total_outgoing,
                    SUM(overdue_count) as total_overdue,
                    SUM(lost_count) as total_lost,
                    COUNT(*) as days
                FROM statistics
                WHERE date >= ? AND date <= ?
            ''', (start_date, end_date))
        else:
            # 默认获取全部统计
            cursor.execute('''
                SELECT 
                    SUM(incoming_count) as total_incoming,
                    SUM(outgoing_count) as total_outgoing,
                    SUM(overdue_count) as total_overdue,
                    SUM(lost_count) as total_lost,
                    COUNT(*) as days
                FROM statistics
            ''')
        
        row = cursor.fetchone()
        conn.close()
        
        return {
            'total_incoming': row['total_incoming'] or 0,
            'total_outgoing': row['total_outgoing'] or 0,
            'total_overdue': row['total_overdue'] or 0,
            'total_lost': row['total_lost'] or 0,
            'days': row['days'] or 0
        }
    
    def get_daily_statistics(self, start_date: str, end_date: str) -> List[dict]:
        """
        获取每日统计信息
        
        参数:
            start_date: 开始日期 (YYYY-MM-DD)
            end_date: 结束日期 (YYYY-MM-DD)
            
        返回:
            每日统计数据列表
        """
        conn = self._get_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT date, incoming_count, outgoing_count, overdue_count, lost_count
            FROM statistics
            WHERE date >= ? AND date <= ?
            ORDER BY date ASC
        ''', (start_date, end_date))
        
        rows = cursor.fetchall()
        conn.close()
        
        return [dict(row) for row in rows]
