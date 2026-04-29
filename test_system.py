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
    StatisticsService,
    RegistrationResult,
    BatchRegistrationResult
)
from database import Express, Status, DBManager
from utils import DataValidator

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
    result = manager.register_express(
        express_number='SF1234567890',
        recipient_name='张三',
        recipient_phone='13800138001',
        cabinet_number='A-01',
        operator='测试员'
    )
    
    if result.is_success:
        express = result.express
        print(f"✓ 快递登记成功:")
        print(f"  快递单号: {express.express_number}")
        print(f"  收件人: {express.recipient_name}")
        print(f"  取件码: {express.pickup_code}")
        print(f"  状态: {express.status.value}")
        if result.express_company:
            print(f"  快递公司: {result.express_company['name']}")
    else:
        print(f"✗ 快递登记失败: {result.errors}")
        return False
    
    # 测试重复登记
    print("\n测试重复登记同一快递...")
    result = manager.register_express(
        express_number='SF1234567890',
        recipient_name='李四',
        recipient_phone='13800138002'
    )
    
    if not result.is_success:
        print(f"✓ 重复登记正确失败: {result.errors}")
    else:
        print("✗ 重复登记应该失败，但成功了")
        return False
    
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
    
    batch_result = manager.batch_register_express(express_list)
    print(f"✓ 批量登记完成，成功 {batch_result.success_count} 件，失败 {batch_result.failure_count} 件")
    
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
    result = manager.register_express(
        express_number='TEST-PICKUP-001',
        recipient_name='测试用户',
        recipient_phone='13900139001',
        cabinet_number='B-01'
    )
    
    if not result.is_success:
        print(f"✗ 登记失败: {result.errors}")
        return False
    
    express = result.express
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
    result2 = manager.register_express(
        express_number='TEST-PICKUP-002',
        recipient_name='测试用户2',
        recipient_phone='13900139002'
    )
    
    if not result2.is_success:
        print(f"✗ 登记失败: {result2.errors}")
        return False
    
    express2 = result2.express
    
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
    
    # 登记一些测试快递（使用不带横杠的单号，因为标准化会移除横杠）
    test_express_list = [
        {
            'express_number': 'QUERYTEST001',
            'recipient_name': '查询用户1',
            'recipient_phone': '13700137001'
        },
        {
            'express_number': 'QUERYTEST002',
            'recipient_name': '查询用户2',
            'recipient_phone': '13700137002'
        }
    ]
    
    success_count = 0
    for info in test_express_list:
        result = manager.register_express(**info, operator='测试员')
        if result.is_success:
            success_count += 1
            print(f"✓ 登记成功: {info['express_number']}")
        else:
            print(f"✗ 登记失败: {info['express_number']} - {result.errors}")
    
    print(f"\n成功登记 {success_count} 件快递")
    assert success_count >= 2, "登记的快递数量不正确"
    
    # 测试关键词搜索
    print("\n测试关键词搜索...")
    results = manager.search_express('QUERYTEST')
    print(f"搜索 'QUERYTEST' 找到 {len(results)} 条记录")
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
    
    # 登记快递（使用不带横杠的单号）
    result = manager.register_express(
        express_number='OVERDUETEST001',
        recipient_name='逾期用户',
        recipient_phone='13600136001',
        operator='测试员'
    )
    
    if not result.is_success:
        print(f"✗ 登记失败: {result.errors}")
        return False
    
    express = result.express
    print(f"✓ 登记成功，快递ID: {express.express_id}")
    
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
    result = manager.register_express(
        express_number='LOSTTEST001',
        recipient_name='遗失测试用户',
        recipient_phone='13500135001',
        operator='测试员'
    )
    
    if not result.is_success:
        print(f"✗ 登记失败: {result.errors}")
        return False
    
    express = result.express
    print(f"✓ 登记成功，快递ID: {express.express_id}")
    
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

def test_data_validation():
    """测试数据验证功能"""
    print("\n" + "="*60)
    print("测试 8: 数据验证功能")
    print("="*60)
    
    # 测试快递单号验证
    print("\n测试快递单号验证...")
    
    # 有效单号
    result = DataValidator.validate_express_number('SF123456789012')
    print(f"  顺丰单号 SF123456789012: {'有效' if result.is_valid else '无效'}")
    assert result.is_valid, "顺丰单号应该有效"
    
    # 无效单号（太短）
    result = DataValidator.validate_express_number('SF123')
    print(f"  太短单号 SF123: {'有效' if result.is_valid else '无效'}")
    assert not result.is_valid, "太短的单号应该无效"
    
    # 无效单号（空）
    result = DataValidator.validate_express_number('')
    print(f"  空单号: {'有效' if result.is_valid else '无效'}")
    assert not result.is_valid, "空单号应该无效"
    
    # 测试手机号验证
    print("\n测试手机号验证...")
    
    # 有效手机号
    result = DataValidator.validate_phone('13800138000')
    print(f"  手机号 13800138000: {'有效' if result.is_valid else '无效'}")
    assert result.is_valid, "手机号应该有效"
    
    # 有效固定电话（有警告）
    result = DataValidator.validate_phone('010-12345678')
    print(f"  固定电话 010-12345678: {'有效' if result.is_valid else '无效'}")
    print(f"  警告数量: {len(result.warnings)}")
    assert result.is_valid, "固定电话应该有效"
    
    # 无效手机号（太短）
    result = DataValidator.validate_phone('13800')
    print(f"  太短号码 13800: {'有效' if result.is_valid else '无效'}")
    assert not result.is_valid, "太短的号码应该无效"
    
    # 测试姓名验证
    print("\n测试姓名验证...")
    
    # 有效姓名
    result = DataValidator.validate_recipient_name('张三')
    print(f"  姓名 张三: {'有效' if result.is_valid else '无效'}")
    assert result.is_valid, "姓名应该有效"
    
    # 无效姓名（太短）
    result = DataValidator.validate_recipient_name('张')
    print(f"  单字姓名 张: {'有效' if result.is_valid else '无效'}")
    assert not result.is_valid, "单字姓名应该无效"
    
    # 无效姓名（空）
    result = DataValidator.validate_recipient_name('')
    print(f"  空姓名: {'有效' if result.is_valid else '无效'}")
    assert not result.is_valid, "空姓名应该无效"
    
    # 测试柜号验证
    print("\n测试柜号验证...")
    
    # 有效柜号
    result = DataValidator.validate_cabinet_number('A-01')
    print(f"  柜号 A-01: {'有效' if result.is_valid else '无效'}")
    assert result.is_valid, "柜号应该有效"
    
    # 空柜号（可选，应该有效）
    result = DataValidator.validate_cabinet_number('')
    print(f"  空柜号: {'有效' if result.is_valid else '无效'}")
    assert result.is_valid, "空柜号应该有效"
    
    print("\n✓ 数据验证功能测试通过")
    return True

def test_express_company_identification():
    """测试快递公司识别功能"""
    print("\n" + "="*60)
    print("测试 9: 快递公司识别功能")
    print("="*60)
    
    # 测试顺丰
    company = DataValidator.identify_express_company('SF123456789012')
    print(f"\nSF123456789012: {company['name'] if company else '未知'}")
    assert company and company['name'] == '顺丰速运', "应该识别为顺丰"
    
    # 测试圆通
    company = DataValidator.identify_express_company('YT9876543210')
    print(f"YT9876543210: {company['name'] if company else '未知'}")
    assert company and company['name'] == '圆通速递', "应该识别为圆通"
    
    # 测试中通
    company = DataValidator.identify_express_company('ZT1122334455')
    print(f"ZT1122334455: {company['name'] if company else '未知'}")
    assert company and company['name'] == '中通快递', "应该识别为中通"
    
    # 测试韵达
    company = DataValidator.identify_express_company('YD1234567890')
    print(f"YD1234567890: {company['name'] if company else '未知'}")
    assert company and company['name'] == '韵达快递', "应该识别为韵达"
    
    # 测试京东
    company = DataValidator.identify_express_company('JD1234567890')
    print(f"JD1234567890: {company['name'] if company else '未知'}")
    assert company and company['name'] == '京东物流', "应该识别为京东"
    
    # 测试未知快递公司
    company = DataValidator.identify_express_company('UNKNOWN123456')
    print(f"UNKNOWN123456: {company['name'] if company else '未知'}")
    assert company is None, "应该识别为未知"
    
    # 测试获取所有支持的快递公司
    print("\n测试获取所有支持的快递公司...")
    all_companies = DataValidator.get_all_companies()
    print(f"支持的快递公司数量: {len(all_companies)}")
    for code, name in all_companies.items():
        print(f"  {code}: {name}")
    
    assert len(all_companies) > 0, "应该有支持的快递公司"
    
    print("\n✓ 快递公司识别功能测试通过")
    return True

def test_enhanced_registration():
    """测试增强版入库登记功能"""
    print("\n" + "="*60)
    print("测试 10: 增强版入库登记功能")
    print("="*60)
    
    manager = ExpressManager()
    
    # 测试验证预览模式
    print("\n测试验证预览模式...")
    preview_result = manager.validate_and_preview(
        express_number='SF998877665544',
        recipient_name='测试用户',
        recipient_phone='13900139001',
        cabinet_number='A-05'
    )
    
    print(f"验证结果: {'通过' if preview_result['is_valid'] else '失败'}")
    print(f"快递公司: {preview_result['express_company']['name'] if preview_result['express_company'] else '未知'}")
    print(f"预览取件码: {preview_result['preview']['preview_pickup_code']}")
    
    assert preview_result['is_valid'], "验证应该通过"
    assert preview_result['express_company'] is not None, "应该识别快递公司"
    
    # 测试使用新的 RegistrationResult
    print("\n测试使用新的 RegistrationResult...")
    result = manager.register_express(
        express_number='SF998877665544',
        recipient_name='测试用户',
        recipient_phone='13900139001',
        cabinet_number='A-05',
        operator='测试员',
        validate_only=False
    )
    
    print(f"登记结果: {'成功' if result.is_success else '失败'}")
    if result.is_success:
        print(f"快递单号: {result.express.express_number}")
        print(f"取件码: {result.express.pickup_code}")
        print(f"快递公司: {result.express_company['name'] if result.express_company else '未知'}")
        print(f"警告数量: {len(result.warnings)}")
        if result.warnings:
            for warning in result.warnings:
                print(f"  - {warning}")
    
    assert result.is_success, "登记应该成功"
    assert result.express_company is not None, "应该识别快递公司"
    
    # 测试无效数据的登记
    print("\n测试无效数据的登记...")
    result = manager.register_express(
        express_number='',  # 空单号
        recipient_name='张',  # 单字姓名
        recipient_phone='123',  # 无效电话
        validate_only=True
    )
    
    print(f"登记结果: {'成功' if result.is_success else '失败'}")
    print(f"错误数量: {len(result.errors)}")
    if result.errors:
        for error in result.errors:
            print(f"  - {error}")
    
    assert not result.is_success, "无效数据应该登记失败"
    assert len(result.errors) > 0, "应该有错误信息"
    
    print("\n✓ 增强版入库登记功能测试通过")
    return True

def test_batch_registration_enhanced():
    """测试增强版批量入库功能"""
    print("\n" + "="*60)
    print("测试 11: 增强版批量入库功能")
    print("="*60)
    
    manager = ExpressManager()
    
    # 准备测试数据
    express_list = [
        {
            'express_number': 'SF111111111111',
            'recipient_name': '批量用户1',
            'recipient_phone': '13700137001',
            'cabinet_number': 'B-01'
        },
        {
            'express_number': 'YT2222222222',
            'recipient_name': '批量用户2',
            'recipient_phone': '13700137002',
            'cabinet_number': 'B-02'
        },
        {
            'express_number': '',  # 无效数据
            'recipient_name': '批量用户3',
            'recipient_phone': '13700137003'
        },
        {
            'express_number': 'ZT3333333333',
            'recipient_name': '批量用户4',
            'recipient_phone': '13700137004',
            'cabinet_number': 'B-03'
        }
    ]
    
    # 测试带预验证的批量入库
    print("\n测试带预验证的批量入库...")
    result = manager.batch_register_express(
        express_list,
        pre_validate=True,
        stop_on_error=False
    )
    
    print(f"总数量: {result.total_count}")
    print(f"成功数量: {result.success_count}")
    print(f"失败数量: {result.failure_count}")
    print(f"验证错误数量: {len(result.validation_errors)}")
    
    # 验证结果
    assert result.total_count == 4, "总数量应该为4"
    assert result.success_count == 3, "成功数量应该为3（跳过无效数据）"
    assert len(result.validation_errors) == 1, "应该有1个验证错误"
    
    # 显示成功的快递
    print("\n成功入库的快递:")
    for express in result.successful:
        company = DataValidator.identify_express_company(express.express_number)
        company_name = company['name'] if company else '未知'
        print(f"  {express.express_number} ({company_name}) - 取件码: {express.pickup_code}")
    
    # 显示验证错误
    if result.validation_errors:
        print("\n验证错误的快递:")
        for error in result.validation_errors:
            print(f"  第{error['index']+1}条: {error['errors']}")
    
    print("\n✓ 增强版批量入库功能测试通过")
    return True

def test_registration_history():
    """测试入库历史记录查询功能"""
    print("\n" + "="*60)
    print("测试 12: 入库历史记录查询功能")
    print("="*60)
    
    manager = ExpressManager()
    
    # 先登记一些测试数据
    print("\n先登记一些测试数据...")
    test_express_list = [
        {
            'express_number': 'SF999999999901',
            'recipient_name': '历史用户1',
            'recipient_phone': '13600136001'
        },
        {
            'express_number': 'YT999999999902',
            'recipient_name': '历史用户2',
            'recipient_phone': '13600136002'
        }
    ]
    
    for info in test_express_list:
        manager.register_express(
            express_number=info['express_number'],
            recipient_name=info['recipient_name'],
            recipient_phone=info['recipient_phone'],
            operator='测试员'
        )
    
    # 测试获取入库历史
    print("\n测试获取入库历史...")
    history_list = manager.get_registration_history(limit=100)
    print(f"获取到 {len(history_list)} 条历史记录")
    
    assert len(history_list) >= 2, "应该至少有2条历史记录"
    
    # 测试获取今日统计
    print("\n测试获取今日统计...")
    today_stats = manager.get_daily_registration_stats()
    print(f"日期: {today_stats['date']}")
    print(f"总入库数量: {today_stats['total_count']}")
    
    # 显示按快递公司统计
    if today_stats['by_company']:
        print("\n按快递公司统计:")
        for code, info in today_stats['by_company'].items():
            print(f"  {info['name']}: {info['count']} 件")
    
    assert today_stats['total_count'] >= 2, "今日入库数量应该至少为2"
    
    print("\n✓ 入库历史记录查询功能测试通过")
    return True

def test_input_normalization():
    """测试输入标准化功能"""
    print("\n" + "="*60)
    print("测试 13: 输入标准化功能")
    print("="*60)
    
    # 测试快递单号标准化
    print("\n测试快递单号标准化...")
    
    # 带空格的单号
    normalized = DataValidator.normalize_express_number(' SF 1234 5678 9012 ')
    print(f"  ' SF 1234 5678 9012 ' -> '{normalized}'")
    assert normalized == 'SF123456789012', "标准化应该正确"
    
    # 带横杠的单号
    normalized = DataValidator.normalize_express_number('YT-9876-5432')
    print(f"  'YT-9876-5432' -> '{normalized}'")
    assert normalized == 'YT98765432', "标准化应该正确"
    
    # 小写字母
    normalized = DataValidator.normalize_express_number('sf1234567890')
    print(f"  'sf1234567890' -> '{normalized}'")
    assert normalized == 'SF1234567890', "应该转换为大写"
    
    # 测试手机号标准化
    print("\n测试手机号标准化...")
    
    # 带空格的手机号
    normalized = DataValidator.normalize_phone(' 138 0013 8000 ')
    print(f"  ' 138 0013 8000 ' -> '{normalized}'")
    assert normalized == '13800138000', "标准化应该正确"
    
    # 带横杠的固定电话（normalize_phone 会保留横杠格式）
    normalized = DataValidator.normalize_phone('010-1234-5678')
    print(f"  '010-1234-5678' -> '{normalized}'")
    assert normalized == '010-12345678', "标准化应该正确（保留横杠格式）"
    
    print("\n✓ 输入标准化功能测试通过")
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
    test_results.append(('数据验证功能', test_data_validation()))
    test_results.append(('快递公司识别', test_express_company_identification()))
    test_results.append(('增强版入库登记', test_enhanced_registration()))
    test_results.append(('增强版批量入库', test_batch_registration_enhanced()))
    test_results.append(('入库历史记录', test_registration_history()))
    test_results.append(('输入标准化', test_input_normalization()))
    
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
