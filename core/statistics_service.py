from datetime import datetime, timedelta
from typing import List, Dict, Optional
from collections import defaultdict
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import DBManager, Express, Status

class StatisticsService:
    """统计分析服务"""
    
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
    
    def get_basic_statistics(self) -> Dict:
        """
        获取基本统计信息
        
        返回:
            基本统计数据字典
        """
        # 获取所有快递
        all_express = self.db_manager.get_all_express()
        
        # 按状态统计
        status_count = defaultdict(int)
        for express in all_express:
            status_count[express.status.value] += 1
        
        # 获取今日统计
        today = datetime.now().strftime('%Y-%m-%d')
        today_start = datetime.strptime(today, '%Y-%m-%d')
        today_end = today_start + timedelta(days=1)
        
        today_incoming = 0
        today_outgoing = 0
        
        for express in all_express:
            # 统计今日入库
            if express.arrival_time:
                if isinstance(express.arrival_time, str):
                    arrival_time = datetime.strptime(express.arrival_time, '%Y-%m-%d %H:%M:%S')
                else:
                    arrival_time = express.arrival_time
                
                if today_start <= arrival_time < today_end:
                    today_incoming += 1
            
            # 统计今日出库
            if express.pickup_time:
                if isinstance(express.pickup_time, str):
                    pickup_time = datetime.strptime(express.pickup_time, '%Y-%m-%d %H:%M:%S')
                else:
                    pickup_time = express.pickup_time
                
                if today_start <= pickup_time < today_end:
                    today_outgoing += 1
        
        return {
            'total_express': len(all_express),
            'status_count': dict(status_count),
            'today_incoming': today_incoming,
            'today_outgoing': today_outgoing,
            'pending_count': status_count.get(Status.PENDING.value, 0),
            'picked_count': status_count.get(Status.PICKED.value, 0),
            'overdue_count': status_count.get(Status.OVERDUE.value, 0),
            'lost_count': status_count.get(Status.LOST.value, 0)
        }
    
    def get_period_statistics(self, period: str = 'week') -> Dict:
        """
        获取指定周期的统计信息
        
        参数:
            period: 统计周期，可选值：'week'(周), 'month'(月), 'year'(年)
            
        返回:
            周期统计数据字典
        """
        today = datetime.now()
        
        if period == 'week':
            start_date = today - timedelta(days=7)
            date_format = '%Y-%m-%d'
            group_by = 'day'
        elif period == 'month':
            start_date = today - timedelta(days=30)
            date_format = '%Y-%m-%d'
            group_by = 'day'
        elif period == 'year':
            start_date = today - timedelta(days=365)
            date_format = '%Y-%m'
            group_by = 'month'
        else:
            raise ValueError(f'不支持的统计周期: {period}')
        
        # 获取所有快递
        all_express = self.db_manager.get_all_express()
        
        # 按日期分组统计
        daily_incoming = defaultdict(int)
        daily_outgoing = defaultdict(int)
        
        for express in all_express:
            # 统计入库
            if express.arrival_time:
                if isinstance(express.arrival_time, str):
                    arrival_time = datetime.strptime(express.arrival_time, '%Y-%m-%d %H:%M:%S')
                else:
                    arrival_time = express.arrival_time
                
                if arrival_time >= start_date:
                    date_key = arrival_time.strftime(date_format)
                    daily_incoming[date_key] += 1
            
            # 统计出库
            if express.pickup_time:
                if isinstance(express.pickup_time, str):
                    pickup_time = datetime.strptime(express.pickup_time, '%Y-%m-%d %H:%M:%S')
                else:
                    pickup_time = express.pickup_time
                
                if pickup_time >= start_date:
                    date_key = pickup_time.strftime(date_format)
                    daily_outgoing[date_key] += 1
        
        # 生成完整的日期列表
        date_list = []
        current_date = start_date
        
        while current_date <= today:
            if group_by == 'day':
                date_list.append(current_date.strftime(date_format))
                current_date += timedelta(days=1)
            else:  # month
                month_key = current_date.strftime(date_format)
                if month_key not in date_list:
                    date_list.append(month_key)
                # 下个月
                if current_date.month == 12:
                    current_date = datetime(current_date.year + 1, 1, 1)
                else:
                    current_date = datetime(current_date.year, current_date.month + 1, 1)
        
        # 构建图表数据
        chart_data = []
        for date in date_list:
            chart_data.append({
                'date': date,
                'incoming': daily_incoming.get(date, 0),
                'outgoing': daily_outgoing.get(date, 0)
            })
        
        # 计算统计汇总
        total_incoming = sum(daily_incoming.values())
        total_outgoing = sum(daily_outgoing.values())
        
        return {
            'period': period,
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': today.strftime('%Y-%m-%d'),
            'total_incoming': total_incoming,
            'total_outgoing': total_outgoing,
            'chart_data': chart_data,
            'daily_incoming': dict(daily_incoming),
            'daily_outgoing': dict(daily_outgoing)
        }
    
    def get_efficiency_statistics(self) -> Dict:
        """
        获取效率统计信息
        
        返回:
            效率统计数据字典
        """
        all_express = self.db_manager.get_all_express()
        
        # 计算平均取件时间
        pickup_times = []
        for express in all_express:
            if express.status == Status.PICKED and express.arrival_time and express.pickup_time:
                if isinstance(express.arrival_time, str):
                    arrival_time = datetime.strptime(express.arrival_time, '%Y-%m-%d %H:%M:%S')
                else:
                    arrival_time = express.arrival_time
                
                if isinstance(express.pickup_time, str):
                    pickup_time = datetime.strptime(express.pickup_time, '%Y-%m-%d %H:%M:%S')
                else:
                    pickup_time = express.pickup_time
                
                hours = (pickup_time - arrival_time).total_seconds() / 3600
                pickup_times.append(hours)
        
        avg_pickup_hours = sum(pickup_times) / len(pickup_times) if pickup_times else 0
        
        # 计算逾期率
        total_picked = sum(1 for e in all_express if e.status == Status.PICKED)
        total_overdue = sum(1 for e in all_express if e.status == Status.OVERDUE)
        total_lost = sum(1 for e in all_express if e.status == Status.LOST)
        
        total_handled = total_picked + total_overdue + total_lost
        overdue_rate = (total_overdue / total_handled * 100) if total_handled > 0 else 0
        lost_rate = (total_lost / total_handled * 100) if total_handled > 0 else 0
        
        # 按时间段统计取件效率
        from collections import defaultdict
        
        # 按小时统计取件分布
        pickup_by_hour = defaultdict(int)
        for express in all_express:
            if express.status == Status.PICKED and express.pickup_time:
                if isinstance(express.pickup_time, str):
                    pickup_time = datetime.strptime(express.pickup_time, '%Y-%m-%d %H:%M:%S')
                else:
                    pickup_time = express.pickup_time
                
                pickup_by_hour[pickup_time.hour] += 1
        
        # 按取件时长分组
        duration_groups = {
            '0-1小时': 0,
            '1-6小时': 0,
            '6-24小时': 0,
            '1-3天': 0,
            '3天以上': 0
        }
        
        for hours in pickup_times:
            if hours <= 1:
                duration_groups['0-1小时'] += 1
            elif hours <= 6:
                duration_groups['1-6小时'] += 1
            elif hours <= 24:
                duration_groups['6-24小时'] += 1
            elif hours <= 72:
                duration_groups['1-3天'] += 1
            else:
                duration_groups['3天以上'] += 1
        
        return {
            'avg_pickup_hours': round(avg_pickup_hours, 2),
            'avg_pickup_days': round(avg_pickup_hours / 24, 2),
            'total_picked': total_picked,
            'total_overdue': total_overdue,
            'total_lost': total_lost,
            'overdue_rate': round(overdue_rate, 2),
            'lost_rate': round(lost_rate, 2),
            'pickup_by_hour': dict(pickup_by_hour),
            'duration_groups': duration_groups
        }
    
    def get_operator_statistics(self) -> Dict:
        """
        获取操作员统计信息
        
        返回:
            操作员统计数据字典
        """
        all_express = self.db_manager.get_all_express()
        
        # 按操作员统计
        operator_stats = defaultdict(lambda: {
            'incoming': 0,
            'outgoing': 0,
            'lost': 0
        })
        
        for express in all_express:
            operator = express.operator or '未知'
            
            # 统计入库
            if express.arrival_time:
                operator_stats[operator]['incoming'] += 1
            
            # 统计出库
            if express.status == Status.PICKED:
                operator_stats[operator]['outgoing'] += 1
            
            # 统计遗失
            if express.status == Status.LOST:
                operator_stats[operator]['lost'] += 1
        
        # 转换为列表格式
        operator_list = []
        for operator, stats in operator_stats.items():
            operator_list.append({
                'operator': operator,
                'incoming': stats['incoming'],
                'outgoing': stats['outgoing'],
                'lost': stats['lost'],
                'efficiency': round(stats['outgoing'] / stats['incoming'] * 100, 2) if stats['incoming'] > 0 else 0
            })
        
        # 按入库数量排序
        operator_list.sort(key=lambda x: x['incoming'], reverse=True)
        
        return {
            'total_operators': len(operator_list),
            'operator_statistics': operator_list
        }
    
    def get_daily_trend(self, days: int = 7) -> Dict:
        """
        获取每日趋势统计
        
        参数:
            days: 统计天数，默认7天
            
        返回:
            每日趋势数据字典
        """
        today = datetime.now()
        start_date = today - timedelta(days=days - 1)
        
        # 生成日期列表
        date_list = []
        current_date = start_date
        while current_date <= today:
            date_list.append(current_date.strftime('%Y-%m-%d'))
            current_date += timedelta(days=1)
        
        # 获取所有快递
        all_express = self.db_manager.get_all_express()
        
        # 按日期统计
        daily_data = defaultdict(lambda: {
            'incoming': 0,
            'outgoing': 0,
            'pending': 0
        })
        
        for express in all_express:
            # 统计入库
            if express.arrival_time:
                if isinstance(express.arrival_time, str):
                    arrival_time = datetime.strptime(express.arrival_time, '%Y-%m-%d %H:%M:%S')
                else:
                    arrival_time = express.arrival_time
                
                date_key = arrival_time.strftime('%Y-%m-%d')
                if date_key in date_list:
                    daily_data[date_key]['incoming'] += 1
            
            # 统计出库
            if express.pickup_time:
                if isinstance(express.pickup_time, str):
                    pickup_time = datetime.strptime(express.pickup_time, '%Y-%m-%d %H:%M:%S')
                else:
                    pickup_time = express.pickup_time
                
                date_key = pickup_time.strftime('%Y-%m-%d')
                if date_key in date_list:
                    daily_data[date_key]['outgoing'] += 1
        
        # 计算每日待取件数量（滚动计算）
        pending_count = 0
        trend_data = []
        
        for date in date_list:
            data = daily_data[date]
            pending_count += data['incoming'] - data['outgoing']
            data['pending'] = max(0, pending_count)
            
            trend_data.append({
                'date': date,
                'incoming': data['incoming'],
                'outgoing': data['outgoing'],
                'pending': data['pending']
            })
        
        return {
            'days': days,
            'start_date': start_date.strftime('%Y-%m-%d'),
            'end_date': today.strftime('%Y-%m-%d'),
            'trend_data': trend_data
        }
    
    def export_statistics(self, format: str = 'dict') -> Dict:
        """
        导出统计报表
        
        参数:
            format: 导出格式，目前支持 'dict'
            
        返回:
            完整的统计报表
        """
        return {
            'basic': self.get_basic_statistics(),
            'weekly': self.get_period_statistics('week'),
            'monthly': self.get_period_statistics('month'),
            'efficiency': self.get_efficiency_statistics(),
            'operators': self.get_operator_statistics(),
            'trend': self.get_daily_trend(7),
            'generated_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
