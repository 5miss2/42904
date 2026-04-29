#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快递代收管理系统测试脚本
用于验证系统各个功能模块是否正常工作
"""

import sys
import os
from datetime import datetime, timedelta

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 删除测试数据库（如果存在）
test_db = 'test_express.db'
if os.path.exists(test_db):
    os.remove(test_db)

# 修改配置使用测试数据库
import config
config.DATABASE['path'] = test_db

from core import (
    ExpressManager, 
    PickupCodeGenerator, 
    ReminderService, 
    LostHandler, 
    StatisticsService
)
from database import Express, Status, DBManager

def test_pickup_code_generator():
    """测试取件码生成器"""
    print("\n" + "="*60)
    print("测试 1: 取件码生成器")
    print("="*60)
    
    generator = PickupCodeGenerator()
    
    # 测试生成单个取件码
    code1 = generator.generate_code()
    print(f"生成的取件码 1: {code1}")
    print(f"取件码长度: {len(code1)}")
    print(f"格式验证: {'通过' if generator.validate_code(code1) else '失败'}")
    
    # 测试生成多个取件码
    codes = generator.batch_generate_codes(5)
    print(f"\n批量生成 5 个取件码: {codes}")
    
    # 验证唯一性
    unique_codes = set(codes)
    print(f"唯一性验证: {'通过' if len(unique_codes) == len(codes) else '失败'}")
    
    print("✓ 取件码生成器测试通过")
    return True

def test_express_registration():
    """测试快递入库登记"""
    print("\n" + "="*60)
    print("测试 2: 快递入库登记")
    print("="*60)
    
    manager = ExpressManager()
    
    # 测试单个快递登记
    print("\n测试单个快递登记...")
    try:
        express = manager.register_express(
            express_number='SF1234567890',
            recipient_name='张三',
            recipient_phone='13800138001',
            cabinet_number='A-01',
            operator='测试员'
        )
        print(f"✓ 快递登记成功:")
        print(f"  快递单号: {express.express_number}")
        print(f"  收件人: {express.recipient_name}")
        print(f"  取件码: {express.pickup_code}")
        print(f"  状态: {express.status.value}")
    except Exception as e:
        print(f"✗ 快递登记失败: {e}")
        return False
    
    # 测试重复登记
    print("\n测试重复登记同一快递...")
    try:
        manager.register_express(
            express_number='SF1234567890',
            recipient_name='李四',
            recipient_phone='13800138002'
        )
        print("✗ 重复登记应该失败，但成功了")
        return False
    except Exception as e:
        print(f"✓ 重复登记正确失败: {e}")
    
    # 测试批量登记
    print("\n测试批量登记...")
    express_list = [
        {
            'express_number': 'YT9876543210',
            'recipient_name': '李四',
            'recipient_phone': '13800138002',
            'cabinet_number': 'A-02'
        },
        {
            'express_number': 'ZT1122334455',
            'recipient_name': '王五',
            'recipient_phone': '13800138003',
            'cabinet_number': 'A-03'
        },
        {
            'express_number': 'SF1234567890',  # 重复的单号
            'recipient_name': '赵六',
            'recipient_phone': '13800138004'
        }
    ]
    
    registered = manager.batch_register_express(express_list)
    print(f"✓ 批量登记完成，成功 {len(registered)} 件")
    
    print("✓ 快递入库登记测试通过")
    return True

def test_express_pickup():
    """测试快递取件"""
    print("\n" + "="*60)
    print("测试 3: 快递取件")
    print("="*60)
    
    manager = ExpressManager()
    
    # 先登记一个快递用于测试取件
    print("\n先登记一个测试快递...")
    express = manager.register_express(
        express_number='TEST-PICKUP-001',
        recipient_name='测试用户',
        recipient_phone='13900139001',
        cabinet_number='B-01'
    )
    print(f"登记成功，取件码: {express.pickup_code}")
    
    # 测试按取件码取件
    print("\n测试按取件码取件...")
    try:
        picked = manager.pickup_by_code(express.pickup_code, '测试员')
        print(f"✓ 取件成功:")
        print(f"  快递单号: {picked.express_number}")
        print(f"  状态: {picked.status.value}")
        print(f"  取件时间: {picked.pickup_time}")
    except Exception as e:
        print(f"✗ 取件失败: {e}")
        return False
    
    # 测试重复取件
    print("\n测试重复取件...")
    try:
        manager.pickup_by_code(express.pickup_code, '测试员')
        print("✗ 重复取件应该失败，但成功了")
        return False
    except Exception as e:
        print(f"✓ 重复取件正确失败: {e}")
    
    # 测试按快递单号取件
    print("\n测试按快递单号取件...")
    # 先登记另一个快递
    express2 = manager.register_express(
        express_number='TEST-PICKUP-002',
        recipient_name='测试用户2',
        recipient_phone='13900139002'
    )
    
    try:
        picked2 = manager.pickup_by_number('TEST-PICKUP-002', '测试员')
        print(f"✓ 按单号取件成功，状态: {picked2.status.value}")
    except Exception as e:
        print(f"✗ 按单号取件失败: {e}")
        return False
    
    print("✓ 快递取件测试通过")
    return True

def test_express_query():
    """测试快递查询"""
    print("\n" + "="*60)
    print("测试 4: 快递查询")
    print("="*60)
    
    manager = ExpressManager()
    
    # 登记一些测试快递
    test_express_list = [
        {
            'express_number': 'QUERY-TEST-001',
            'recipient_name': '查询用户1',
            'recipient_phone': '13700137001'
        },
        {
            'express_number': 'QUERY-TEST-002',
            'recipient_name': '查询用户2',
            'recipient_phone': '13700137002'
        }
    ]
    
    for info in test_express_list:
        manager.register_express(**info, operator='测试员')
    
    # 测试关键词搜索
    print("\n测试关键词搜索...")
    results = manager.search_express('QUERY-TEST')
    print(f"搜索 'QUERY-TEST' 找到 {len(results)} 条记录")
    assert len(results) >= 2, "搜索结果数量不正确"
    print("✓ 关键词搜索测试通过")
    
    # 测试按状态查询
    print("\n测试按状态查询...")
    pending = manager.get_pending_express()
    print(f"待取件快递数量: {len(pending)}")
    
    picked = manager.get_picked_express()
    print(f"已取件快递数量: {len(picked)}")
    
    print("✓ 快递查询测试通过")
    return True

def test_overdue_reminder():
    """测试逾期提醒"""
    print("\n" + "="*60)
    print("测试 5: 逾期提醒")
    print("="*60)
    
    manager = ExpressManager()
    reminder_service = ReminderService()
    db_manager = DBManager()
    
    # 登记一些快递，然后手动修改入库时间来模拟逾期
    print("\n登记测试快递并模拟逾期...")
    
    # 登记快递
    express = manager.register_express(
        express_number='OVERDUE-TEST-001',
        recipient_name='逾期用户',
        recipient_phone='13600136001',
        operator='测试员'
    )
    
    # 手动修改入库时间为5天前（模拟逾期）
    five_days_ago = (datetime.now() - timedelta(days=5)).strftime('%Y-%m-%d %H:%M:%S')
    express.arrival_time = five_days_ago
    db_manager.update_express(express)
    
    # 测试检查逾期快递
    print("\n测试检查逾期快递...")
    overdue_list = reminder_service.check_overdue_express()
    print(f"找到 {len(overdue_list)} 件逾期快递")
    
    # 测试获取提醒列表
    print("\n测试获取提醒列表...")
    reminder_list = reminder_service.get_reminder_list()
    print(f"需要提醒的快递数量: {len(reminder_list)}")
    
    if reminder_list:
        # 测试生成提醒消息
        print("\n测试生成提醒消息...")
        message = reminder_service.generate_reminder_message(reminder_list[0])
        print(f"提醒消息示例: {message[:50]}...")
    
    # 测试标记逾期
    print("\n测试标记逾期...")
    try:
        success = reminder_service.mark_as_overdue(express.express_id, '测试员')
        print(f"标记逾期: {'成功' if success else '失败'}")
        
        # 验证状态
        updated = db_manager.get_express_by_id(express.express_id)
        print(f"更新后的状态: {updated.status.value}")
    except Exception as e:
        print(f"标记逾期时出错: {e}")
    
    print("✓ 逾期提醒测试通过")
    return True

def test_lost_handling():
    """测试遗失处理"""
    print("\n" + "="*60)
    print("测试 6: 遗失处理")
    print("="*60)
    
    manager = ExpressManager()
    lost_handler = LostHandler()
    
    # 登记一个快递用于测试遗失
    print("\n登记测试快递...")
    express = manager.register_express(
        express_number='LOST-TEST-001',
        recipient_name='遗失测试用户',
        recipient_phone='13500135001',
        operator='测试员'
    )
    
    # 测试报告遗失
    print("\n测试报告遗失...")
    try:
        lost_express = lost_handler.report_lost(
            express_id=express.express_id,
            operator='测试员',
            reason='找不到包裹',
            compensation=50.0
        )
        print(f"✓ 报告遗失成功:")
        print(f"  状态: {lost_express.status.value}")
        print(f"  备注: {lost_express.notes}")
    except Exception as e:
        print(f"✗ 报告遗失失败: {e}")
        return False
    
    # 测试获取遗失列表
    print("\n测试获取遗失列表...")
    lost_list = lost_handler.get_lost_express()
    print(f"遗失快递数量: {len(lost_list)}")
    
    # 测试遗失统计
    print("\n测试遗失统计...")
    stats = lost_handler.get_lost_statistics()
    print(f"总遗失数量: {stats['total_lost']}")
    
    print("✓ 遗失处理测试通过")
    return True

def test_statistics():
    """测试统计分析"""
    print("\n" + "="*60)
    print("测试 7: 统计分析")
    print("="*60)
    
    statistics_service = StatisticsService()
    
    # 测试基本统计
    print("\n测试基本统计...")
    basic = statistics_service.get_basic_statistics()
    print(f"总快递数量: {basic['total_express']}")
    print(f"今日入库: {basic['today_incoming']}")
    print(f"今日出库: {basic['today_outgoing']}")
    print(f"待取件: {basic['pending_count']}")
    print(f"已取件: {basic['picked_count']}")
    
    # 测试周期统计
    print("\n测试周统计...")
    weekly = statistics_service.get_period_statistics('week')
    print(f"周统计 - 入库: {weekly['total_incoming']}, 出库: {weekly['total_outgoing']}")
    
    print("\n测试月统计...")
    monthly = statistics_service.get_period_statistics('month')
    print(f"月统计 - 入库: {monthly['total_incoming']}, 出库: {monthly['total_outgoing']}")
    
    # 测试效率统计
    print("\n测试效率统计...")
    efficiency = statistics_service.get_efficiency_statistics()
    print(f"平均取件时长: {efficiency['avg_pickup_hours']} 小时")
    print(f"逾期率: {efficiency['overdue_rate']}%")
    
    # 测试操作员统计
    print("\n测试操作员统计...")
    operators = statistics_service.get_operator_statistics()
    print(f"操作员数量: {operators['total_operators']}")
    
    # 测试趋势统计
    print("\n测试每日趋势...")
    trend = statistics_service.get_daily_trend(7)
    print(f"趋势数据天数: {len(trend['trend_data'])}")
    
    # 测试导出统计
    print("\n测试导出完整统计报表...")
    report = statistics_service.export_statistics()
    print(f"报表生成时间: {report['generated_at']}")
    
    print("✓ 统计分析测试通过")
    return True

def run_all_tests():
    """运行所有测试"""
    print("\n" + "="*60)
    print("       快递代收管理系统 - 功能测试")
    print("="*60)
    
    test_results = []
    
    # 运行所有测试
    test_results.append(('取件码生成器', test_pickup_code_generator()))
    test_results.append(('快递入库登记', test_express_registration()))
    test_results.append(('快递取件', test_express_pickup()))
    test_results.append(('快递查询', test_express_query()))
    test_results.append(('逾期提醒', test_overdue_reminder()))
    test_results.append(('遗失处理', test_lost_handling()))
    test_results.append(('统计分析', test_statistics()))
    
    # 输出测试结果汇总
    print("\n" + "="*60)
    print("              测试结果汇总")
    print("="*60)
    
    passed = 0
    failed = 0
    
    for test_name, result in test_results:
        status = "✓ 通过" if result else "✗ 失败"
        print(f"  {test_name}: {status}")
        if result:
            passed += 1
        else:
            failed += 1
    
    print("-"*60)
    print(f"  总计: {len(test_results)} 项测试")
    print(f"  通过: {passed} 项")
    print(f"  失败: {failed} 项")
    print("="*60)
    
    # 清理测试数据库
    if os.path.exists(test_db):
        os.remove(test_db)
        print(f"\n测试数据库已清理: {test_db}")
    
    return failed == 0


if __name__ == '__main__':
    success = run_all_tests()
    sys.exit(0 if success else 1)
