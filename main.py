#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
快递代收管理系统
基于 Python 开发，完整实现快递入库、取件码生成、代收登记、批量出库、
逾期提醒、遗失处理、统计分析等核心功能。
"""

import sys
import os
from datetime import datetime

# 添加模块路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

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
import config

class ExpressDeliverySystem:
    """快递代收管理系统主类"""
    
    def __init__(self):
        """初始化系统"""
        self.express_manager = ExpressManager()
        self.code_generator = PickupCodeGenerator()
        self.reminder_service = ReminderService()
        self.lost_handler = LostHandler()
        self.statistics_service = StatisticsService()
        self.current_operator = config.SYSTEM['operator']
        
        # 显示系统欢迎信息
        self.show_welcome()
    
    def show_welcome(self):
        """显示欢迎信息"""
        print("\n" + "="*60)
        print(f"      {config.SYSTEM['name']} v{config.SYSTEM['version']}")
        print("="*60)
        print("  功能列表：")
        print("  1. 快递入库登记（增强版）")
        print("  2. 快递取件")
        print("  3. 快递查询")
        print("  4. 入库历史记录")
        print("  5. 逾期提醒管理")
        print("  6. 遗失处理")
        print("  7. 统计分析")
        print("  8. 批量操作")
        print("  0. 退出系统")
        print("="*60 + "\n")
    
    def clear_screen(self):
        """清屏"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def main_menu(self):
        """主菜单"""
        while True:
            self.clear_screen()
            self.show_welcome()
            
            try:
                choice = input("请选择功能（输入数字）：").strip()
                
                if choice == '1':
                    self.express_registration()
                elif choice == '2':
                    self.express_pickup()
                elif choice == '3':
                    self.express_query()
                elif choice == '4':
                    self.registration_history()
                elif choice == '5':
                    self.overdue_reminder()
                elif choice == '6':
                    self.lost_handling()
                elif choice == '7':
                    self.statistics_analysis()
                elif choice == '8':
                    self.batch_operations()
                elif choice == '0':
                    print("\n感谢使用快递代收管理系统，再见！")
                    sys.exit(0)
                else:
                    print("\n无效的选择，请重新输入。")
                    input("按回车键继续...")
            
            except KeyboardInterrupt:
                print("\n\n系统已退出。")
                sys.exit(0)
            except Exception as e:
                print(f"\n发生错误：{e}")
                input("按回车键继续...")
    
    def express_registration(self):
        """快递入库登记（增强版）"""
        self.clear_screen()
        print("\n" + "="*60)
        print("            快递入库登记（增强版）")
        print("="*60 + "\n")
        
        print("功能说明：")
        print("  ✓ 自动数据验证（快递单号、手机号格式）")
        print("  ✓ 自动识别快递公司")
        print("  ✓ 支持验证预览模式")
        print("  ✓ 标准化输入格式\n")
        
        print("请选择操作模式：")
        print("1. 直接登记（验证后直接入库）")
        print("2. 验证预览（先验证，确认后再入库）")
        print("0. 返回主菜单")
        
        mode_choice = input("\n请选择模式：").strip()
        
        if mode_choice == '0':
            return
        
        if mode_choice not in ['1', '2']:
            print("无效的选择！")
            input("按回车键继续...")
            return
        
        print("\n" + "-"*60)
        print("请输入快递信息（输入 'q' 返回主菜单）：")
        print("-"*60 + "\n")
        
        while True:
            express_number = input("快递单号：").strip()
            if express_number.lower() == 'q':
                return
            
            if not express_number:
                print("快递单号不能为空，请重新输入。")
                continue
            
            recipient_name = input("收件人姓名：").strip()
            if recipient_name.lower() == 'q':
                return
            
            if not recipient_name:
                print("收件人姓名不能为空，请重新输入。")
                continue
            
            recipient_phone = input("收件人电话：").strip()
            if recipient_phone.lower() == 'q':
                return
            
            if not recipient_phone:
                print("收件人电话不能为空，请重新输入。")
                continue
            
            cabinet_number = input("柜号（可选）：").strip()
            if cabinet_number.lower() == 'q':
                cabinet_number = ''
            
            notes = input("备注（可选）：").strip()
            if notes.lower() == 'q':
                notes = ''
            
            try:
                if mode_choice == '2':
                    # 验证预览模式
                    print("\n" + "-"*60)
                    print("正在验证数据...")
                    
                    preview_result = self.express_manager.validate_and_preview(
                        express_number=express_number,
                        recipient_name=recipient_name,
                        recipient_phone=recipient_phone,
                        cabinet_number=cabinet_number
                    )
                    
                    # 显示验证结果
                    if preview_result['warnings']:
                        print("\n⚠️  警告信息：")
                        for warning in preview_result['warnings']:
                            print(f"   - {warning}")
                    
                    if not preview_result['is_valid']:
                        print("\n❌ 验证失败：")
                        for error in preview_result['errors']:
                            print(f"   - {error}")
                        
                        retry_choice = input("\n是否重新输入？（y/n）：").strip().lower()
                        if retry_choice != 'y':
                            return
                        print("\n" + "-"*60 + "\n")
                        continue
                    
                    # 显示预览信息
                    print("\n✅ 验证通过！预览信息：")
                    print("-"*60)
                    preview = preview_result['preview']
                    print(f"快递单号：{preview['express_number']}")
                    print(f"收件人：{preview['recipient_name']}")
                    print(f"联系电话：{preview['recipient_phone']}")
                    print(f"柜号：{preview['cabinet_number'] if preview['cabinet_number'] else '未设置'}")
                    if preview_result['express_company']:
                        print(f"快递公司：{preview_result['express_company']['name']}")
                    print(f"预计取件码：{preview['preview_pickup_code']}（预览用）")
                    print(f"预计入库时间：{preview['estimated_arrival_time']}")
                    print("-"*60)
                    
                    # 确认是否入库
                    confirm = input("\n确认无误，是否入库？（y/n）：").strip().lower()
                    if confirm != 'y':
                        print("已取消入库。")
                        continue_choice = input("\n是否继续登记？（y/n）：").strip().lower()
                        if continue_choice != 'y':
                            return
                        print("\n" + "-"*60 + "\n")
                        continue
                
                # 执行入库（模式1直接执行，模式2确认后执行）
                result = self.express_manager.register_express(
                    express_number=express_number,
                    recipient_name=recipient_name,
                    recipient_phone=recipient_phone,
                    cabinet_number=cabinet_number,
                    operator=self.current_operator,
                    notes=notes,
                    validate_only=False
                )
                
                if result.is_success:
                    express = result.express
                    
                    # 显示警告信息（如果有）
                    if result.warnings:
                        print("\n⚠️  提示信息：")
                        for warning in result.warnings:
                            print(f"   - {warning}")
                    
                    # 显示成功信息
                    print("\n" + "="*60)
                    print("✅ 快递入库成功！")
                    print("="*60)
                    print(f"快递单号：{express.express_number}")
                    print(f"收件人：{express.recipient_name}")
                    print(f"联系电话：{express.recipient_phone}")
                    print(f"取件码：{express.pickup_code}")
                    print(f"柜号：{express.cabinet_number if express.cabinet_number else '未设置'}")
                    if result.express_company:
                        print(f"快递公司：{result.express_company['name']}")
                    print(f"入库时间：{express.arrival_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.arrival_time, datetime) else express.arrival_time}")
                    print("="*60)
                    
                else:
                    print("\n❌ 入库失败：")
                    for error in result.errors:
                        print(f"   - {error}")
                    
                    if result.warnings:
                        print("\n⚠️  警告信息：")
                        for warning in result.warnings:
                            print(f"   - {warning}")
                
                # 询问是否继续登记
                continue_choice = input("\n是否继续登记快递？（y/n）：").strip().lower()
                if continue_choice != 'y':
                    return
                
                print("\n" + "-"*60 + "\n")
                
            except Exception as e:
                print(f"\n❌ 发生错误：{e}")
                retry_choice = input("是否重新输入？（y/n）：").strip().lower()
                if retry_choice != 'y':
                    return
    
    def registration_history(self):
        """入库历史记录查询"""
        self.clear_screen()
        print("\n" + "="*60)
        print("               入库历史记录查询")
        print("="*60 + "\n")
        
        print("请选择查询方式：")
        print("1. 查看今日入库记录")
        print("2. 查看今日入库统计（按快递公司）")
        print("3. 查看最近100条入库记录")
        print("0. 返回主菜单")
        
        choice = input("\n请选择：").strip()
        
        if choice == '0':
            return
        
        try:
            if choice == '1':
                # 查看今日入库记录
                print("\n正在查询今日入库记录...")
                today_stats = self.express_manager.get_daily_registration_stats()
                
                express_list = today_stats['express_list']
                
                if not express_list:
                    print("\n今日暂无入库记录。")
                else:
                    print(f"\n今日入库记录（共 {today_stats['total_count']} 条）：")
                    
                    # 显示列表
                    print("\n" + "-"*100)
                    print(f"{'序号':<4} {'快递单号':<20} {'收件人':<10} {'电话':<12} {'取件码':<8} {'状态':<8} {'快递公司':<10}")
                    print("-"*100)
                    
                    for i, express_dict in enumerate(express_list, 1):
                        # 识别快递公司
                        company = DataValidator.identify_express_company(express_dict['express_number'])
                        company_name = company['name'] if company else '未知'
                        
                        print(f"{i:<4} {express_dict['express_number']:<20} {express_dict['recipient_name']:<10} {express_dict['recipient_phone']:<12} {express_dict['pickup_code']:<8} {express_dict['status']:<8} {company_name:<10}")
                    
                    print("-"*100)
                    
                    # 查看详细信息
                    detail_choice = input("\n是否查看某条记录的详细信息？（输入序号或 'q' 返回）：").strip()
                    if detail_choice.lower() != 'q':
                        try:
                            index = int(detail_choice) - 1
                            if 0 <= index < len(express_list):
                                express_dict = express_list[index]
                                print("\n" + "="*60)
                                print("               快递详细信息")
                                print("="*60)
                                print(f"快递单号：{express_dict['express_number']}")
                                print(f"收件人：{express_dict['recipient_name']}")
                                print(f"联系电话：{express_dict['recipient_phone']}")
                                print(f"取件码：{express_dict['pickup_code']}")
                                print(f"状态：{express_dict['status']}")
                                print(f"柜号：{express_dict['cabinet_number'] if express_dict['cabinet_number'] else '未设置'}")
                                print(f"入库时间：{express_dict['arrival_time']}")
                                if express_dict['pickup_time']:
                                    print(f"取件时间：{express_dict['pickup_time']}")
                                print(f"操作员：{express_dict['operator'] if express_dict['operator'] else '未记录'}")
                                if express_dict['notes']:
                                    print(f"备注：{express_dict['notes']}")
                                print("="*60)
                            else:
                                print("无效的序号！")
                        except ValueError:
                            print("请输入有效的数字！")
            
            elif choice == '2':
                # 查看今日入库统计
                print("\n正在查询今日入库统计...")
                today_stats = self.express_manager.get_daily_registration_stats()
                
                print("\n" + "="*60)
                print(f"今日入库统计（{today_stats['date']}）")
                print("="*60)
                print(f"总入库数量：{today_stats['total_count']} 件")
                
                if today_stats['by_company']:
                    print("\n按快递公司统计：")
                    print("-"*40)
                    print(f"{'快递公司':<15} {'数量':<8} {'占比':<10}")
                    print("-"*40)
                    
                    total = today_stats['total_count']
                    for code, info in today_stats['by_company'].items():
                        percentage = (info['count'] / total * 100) if total > 0 else 0
                        print(f"{info['name']:<15} {info['count']:<8} {percentage:.1f}%")
                    
                    print("-"*40)
                else:
                    print("\n暂无按快递公司的统计数据。")
                
                print("="*60)
            
            elif choice == '3':
                # 查看最近100条入库记录
                print("\n正在查询最近100条入库记录...")
                history_list = self.express_manager.get_registration_history(limit=100)
                
                if not history_list:
                    print("\n暂无入库记录。")
                else:
                    print(f"\n最近 {len(history_list)} 条入库记录：")
                    
                    # 显示列表
                    print("\n" + "-"*100)
                    print(f"{'序号':<4} {'快递单号':<20} {'收件人':<10} {'电话':<12} {'取件码':<8} {'状态':<8} {'入库时间':<20}")
                    print("-"*100)
                    
                    for i, express in enumerate(history_list, 1):
                        arrival_time = express.arrival_time.strftime('%Y-%m-%d %H:%M') if isinstance(express.arrival_time, datetime) else express.arrival_time
                        print(f"{i:<4} {express.express_number:<20} {express.recipient_name:<10} {express.recipient_phone:<12} {express.pickup_code:<8} {express.status.value:<8} {arrival_time:<20}")
                    
                    print("-"*100)
            
            else:
                print("无效的选择！")
                input("按回车键继续...")
                return
        
        except Exception as e:
            print(f"\n查询失败：{e}")
        
        input("\n按回车键继续...")
    
    def express_pickup(self):
        """快递取件"""
        self.clear_screen()
        print("\n" + "="*60)
        print("               快递取件")
        print("="*60 + "\n")
        
        print("请选择取件方式：")
        print("1. 按取件码取件")
        print("2. 按快递单号取件")
        print("0. 返回主菜单")
        
        choice = input("\n请选择：").strip()
        
        if choice == '0':
            return
        
        try:
            if choice == '1':
                # 按取件码取件
                pickup_code = input("\n请输入取件码：").strip().upper()
                if not pickup_code:
                    print("取件码不能为空！")
                    input("按回车键继续...")
                    return
                
                express = self.express_manager.pickup_by_code(pickup_code, self.current_operator)
                
            elif choice == '2':
                # 按快递单号取件
                express_number = input("\n请输入快递单号：").strip()
                if not express_number:
                    print("快递单号不能为空！")
                    input("按回车键继续...")
                    return
                
                express = self.express_manager.pickup_by_number(express_number, self.current_operator)
            
            else:
                print("无效的选择！")
                input("按回车键继续...")
                return
            
            # 显示取件成功信息
            print("\n" + "-"*60)
            print("取件成功！")
            print(f"快递单号：{express.express_number}")
            print(f"收件人：{express.recipient_name}")
            print(f"联系电话：{express.recipient_phone}")
            print(f"取件码：{express.pickup_code}")
            print(f"入库时间：{express.arrival_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.arrival_time, datetime) else express.arrival_time}")
            print(f"取件时间：{express.pickup_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.pickup_time, datetime) and express.pickup_time else express.pickup_time}")
            print("-"*60 + "\n")
            
        except Exception as e:
            print(f"\n取件失败：{e}")
        
        input("按回车键继续...")
    
    def express_query(self):
        """快递查询"""
        self.clear_screen()
        print("\n" + "="*60)
        print("               快递查询")
        print("="*60 + "\n")
        
        print("请选择查询方式：")
        print("1. 按关键词搜索（快递单号、姓名、电话）")
        print("2. 查看所有待取件快递")
        print("3. 查看所有已取件快递")
        print("4. 查看所有逾期快递")
        print("5. 查看所有遗失快递")
        print("0. 返回主菜单")
        
        choice = input("\n请选择：").strip()
        
        if choice == '0':
            return
        
        try:
            express_list = []
            
            if choice == '1':
                # 关键词搜索
                keyword = input("\n请输入搜索关键词：").strip()
                if not keyword:
                    print("关键词不能为空！")
                    input("按回车键继续...")
                    return
                
                express_list = self.express_manager.search_express(keyword)
                print(f"\n搜索结果（共 {len(express_list)} 条记录）：")
                
            elif choice == '2':
                # 待取件快递
                express_list = self.express_manager.get_pending_express()
                print(f"\n待取件快递列表（共 {len(express_list)} 条记录）：")
                
            elif choice == '3':
                # 已取件快递
                express_list = self.express_manager.get_picked_express()
                print(f"\n已取件快递列表（共 {len(express_list)} 条记录）：")
                
            elif choice == '4':
                # 逾期快递
                express_list = self.reminder_service.check_overdue_express()
                print(f"\n逾期快递列表（共 {len(express_list)} 条记录）：")
                
            elif choice == '5':
                # 遗失快递
                express_list = self.lost_handler.get_lost_express()
                print(f"\n遗失快递列表（共 {len(express_list)} 条记录）：")
            
            else:
                print("无效的选择！")
                input("按回车键继续...")
                return
            
            # 显示查询结果
            if not express_list:
                print("\n没有找到符合条件的快递记录。")
            else:
                self.display_express_list(express_list)
                
                # 查看详细信息
                detail_choice = input("\n是否查看某条记录的详细信息？（输入序号或 'q' 返回）：").strip()
                if detail_choice.lower() != 'q':
                    try:
                        index = int(detail_choice) - 1
                        if 0 <= index < len(express_list):
                            self.display_express_detail(express_list[index])
                        else:
                            print("无效的序号！")
                    except ValueError:
                        print("请输入有效的数字！")
            
        except Exception as e:
            print(f"\n查询失败：{e}")
        
        input("\n按回车键继续...")
    
    def display_express_list(self, express_list):
        """显示快递列表"""
        print("\n" + "-"*100)
        print(f"{'序号':<4} {'快递单号':<20} {'收件人':<10} {'电话':<12} {'取件码':<8} {'状态':<8} {'入库时间':<20}")
        print("-"*100)
        
        for i, express in enumerate(express_list, 1):
            arrival_time = express.arrival_time.strftime('%Y-%m-%d %H:%M') if isinstance(express.arrival_time, datetime) else express.arrival_time
            print(f"{i:<4} {express.express_number:<20} {express.recipient_name:<10} {express.recipient_phone:<12} {express.pickup_code:<8} {express.status.value:<8} {arrival_time:<20}")
        
        print("-"*100)
    
    def display_express_detail(self, express):
        """显示快递详细信息"""
        print("\n" + "="*60)
        print("               快递详细信息")
        print("="*60)
        print(f"快递ID：{express.express_id}")
        print(f"快递单号：{express.express_number}")
        print(f"收件人：{express.recipient_name}")
        print(f"联系电话：{express.recipient_phone}")
        print(f"取件码：{express.pickup_code}")
        print(f"状态：{express.status.value}")
        print(f"柜号：{express.cabinet_number if express.cabinet_number else '未设置'}")
        print(f"入库时间：{express.arrival_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.arrival_time, datetime) else express.arrival_time}")
        if express.pickup_time:
            print(f"取件时间：{express.pickup_time.strftime('%Y-%m-%d %H:%M:%S') if isinstance(express.pickup_time, datetime) else express.pickup_time}")
        print(f"操作员：{express.operator if express.operator else '未记录'}")
        if express.notes:
            print(f"备注：{express.notes}")
        print("="*60 + "\n")
    
    def overdue_reminder(self):
        """逾期提醒管理"""
        self.clear_screen()
        print("\n" + "="*60)
        print("               逾期提醒管理")
        print("="*60 + "\n")
        
        # 获取需要提醒的快递列表
        reminder_list = self.reminder_service.get_reminder_list()
        
        if not reminder_list:
            print("当前没有需要提醒的快递。")
            input("按回车键继续...")
            return
        
        print(f"需要提醒的快递共 {len(reminder_list)} 件：\n")
        
        # 显示提醒列表
        print("-"*80)
        print(f"{'类型':<10} {'快递单号':<20} {'收件人':<10} {'电话':<12} {'取件码':<8} {'详情':<15}")
        print("-"*80)
        
        for item in reminder_list:
            detail = ''
            if item['reminder_type'] == '即将逾期':
                detail = f"剩余{item['days_until_overdue']}天"
            elif item['reminder_type'] == '今日逾期':
                detail = "今日到期"
            else:
                detail = f"逾期{item['days_overdue']}天"
            
            print(f"{item['reminder_type']:<10} {item['express_number']:<20} {item['recipient_name']:<10} {item['recipient_phone']:<12} {item['pickup_code']:<8} {detail:<15}")
        
        print("-"*80 + "\n")
        
        # 显示操作选项
        print("请选择操作：")
        print("1. 生成提醒短信内容")
        print("2. 批量标记逾期快递")
        print("0. 返回主菜单")
        
        choice = input("\n请选择：").strip()
        
        if choice == '1':
            # 生成提醒短信
            print("\n" + "-"*60)
            print("提醒短信内容示例：")
            print("-"*60)
            
            # 显示前3条短信示例
            for i, item in enumerate(reminder_list[:3]):
                message = self.reminder_service.generate_reminder_message(item)
                print(f"\n短信 {i+1}：")
                print(f"收件人：{item['recipient_name']} ({item['recipient_phone']})")
                print(f"内容：{message}")
            
            if len(reminder_list) > 3:
                print(f"\n... 还有 {len(reminder_list) - 3} 条短信未显示")
            
            print("-"*60)
        
        elif choice == '2':
            # 批量标记逾期
            confirm = input("\n确定要批量标记所有逾期快递吗？（y/n）：").strip().lower()
            if confirm == 'y':
                try:
                    marked = self.reminder_service.batch_mark_overdue(self.current_operator)
                    print(f"\n成功标记 {len(marked)} 件快递为逾期状态。")
                except Exception as e:
                    print(f"\n标记失败：{e}")
        
        elif choice == '0':
            return
        
        else:
            print("无效的选择！")
        
        input("\n按回车键继续...")
    
    def lost_handling(self):
        """遗失处理"""
        self.clear_screen()
        print("\n" + "="*60)
        print("               遗失处理")
        print("="*60 + "\n")
        
        print("请选择操作：")
        print("1. 报告快递遗失")
        print("2. 查看遗失快递列表")
        print("3. 查看遗失统计")
        print("0. 返回主菜单")
        
        choice = input("\n请选择：").strip()
        
        if choice == '0':
            return
        
        try:
            if choice == '1':
                # 报告遗失
                print("\n请输入遗失快递信息：")
                express_number = input("快递单号：").strip()
                
                if not express_number:
                    print("快递单号不能为空！")
                    input("按回车键继续...")
                    return
                
                # 先查询快递信息
                express = self.express_manager.search_express(express_number)
                if express:
                    express = express[0]
                    print(f"\n找到快递：")
                    print(f"  快递单号：{express.express_number}")
                    print(f"  收件人：{express.recipient_name}")
                    print(f"  状态：{express.status.value}")
                    
                    if express.status.value in ['已取件', '遗失']:
                        print(f"\n该快递状态为 {express.status.value}，无法报告遗失！")
                        input("按回车键继续...")
                        return
                else:
                    print("\n未找到该快递！")
                    input("按回车键继续...")
                    return
                
                reason = input("遗失原因：").strip()
                compensation_str = input("赔偿金额（可选）：").strip()
                compensation = float(compensation_str) if compensation_str else 0.0
                
                confirm = input("\n确定要报告该快递遗失吗？（y/n）：").strip().lower()
                if confirm == 'y':
                    express = self.lost_handler.report_lost_by_number(
                        express_number, self.current_operator, reason, compensation
                    )
                    print(f"\n成功报告快递遗失！")
                    self.display_express_detail(express)
            
            elif choice == '2':
                # 查看遗失列表
                lost_list = self.lost_handler.get_lost_express()
                
                if not lost_list:
                    print("\n当前没有遗失的快递记录。")
                else:
                    print(f"\n遗失快递列表（共 {len(lost_list)} 条记录）：")
                    self.display_express_list(lost_list)
            
            elif choice == '3':
                # 查看遗失统计
                stats = self.lost_handler.get_lost_statistics()
                
                print("\n" + "-"*60)
                print("遗失统计信息：")
                print("-"*60)
                print(f"总遗失数量：{stats['total_lost']} 件")
                print(f"近7天遗失：{stats['last_7_days']} 件")
                print(f"近30天遗失：{stats['last_30_days']} 件")
                print(f"更早遗失：{stats['earlier']} 件")
                print("-"*60)
            
            else:
                print("无效的选择！")
        
        except Exception as e:
            print(f"\n操作失败：{e}")
        
        input("\n按回车键继续...")
    
    def statistics_analysis(self):
        """统计分析"""
        self.clear_screen()
        print("\n" + "="*60)
        print("               统计分析")
        print("="*60 + "\n")
        
        print("请选择统计类型：")
        print("1. 基本统计")
        print("2. 周统计趋势")
        print("3. 月统计趋势")
        print("4. 效率统计")
        print("5. 操作员统计")
        print("6. 导出完整统计报表")
        print("0. 返回主菜单")
        
        choice = input("\n请选择：").strip()
        
        if choice == '0':
            return
        
        try:
            if choice == '1':
                # 基本统计
                stats = self.statistics_service.get_basic_statistics()
                
                print("\n" + "-"*60)
                print("基本统计信息：")
                print("-"*60)
                print(f"总快递数量：{stats['total_express']} 件")
                print(f"\n今日统计：")
                print(f"  今日入库：{stats['today_incoming']} 件")
                print(f"  今日出库：{stats['today_outgoing']} 件")
                print(f"\n状态分布：")
                print(f"  待取件：{stats['pending_count']} 件")
                print(f"  已取件：{stats['picked_count']} 件")
                print(f"  逾期：{stats['overdue_count']} 件")
                print(f"  遗失：{stats['lost_count']} 件")
                print("-"*60)
            
            elif choice in ['2', '3']:
                # 周期统计
                period = 'week' if choice == '2' else 'month'
                stats = self.statistics_service.get_period_statistics(period)
                
                period_name = '周' if choice == '2' else '月'
                print(f"\n{period_name}统计趋势（{stats['start_date']} 至 {stats['end_date']}）：")
                print("-"*80)
                print(f"总入库：{stats['total_incoming']} 件，总出库：{stats['total_outgoing']} 件")
                print("-"*80)
                
                # 显示图表数据
                print("\n日期趋势：")
                print(f"{'日期':<12} {'入库':<8} {'出库':<8}")
                print("-"*30)
                
                for item in stats['chart_data']:
                    print(f"{item['date']:<12} {item['incoming']:<8} {item['outgoing']:<8}")
                
                print("-"*30)
            
            elif choice == '4':
                # 效率统计
                stats = self.statistics_service.get_efficiency_statistics()
                
                print("\n" + "-"*60)
                print("效率统计信息：")
                print("-"*60)
                print(f"平均取件时长：{stats['avg_pickup_hours']} 小时（约 {stats['avg_pickup_days']} 天）")
                print(f"已取件总数：{stats['total_picked']} 件")
                print(f"逾期总数：{stats['total_overdue']} 件")
                print(f"遗失总数：{stats['total_lost']} 件")
                print(f"逾期率：{stats['overdue_rate']}%")
                print(f"遗失率：{stats['lost_rate']}%")
                print("\n取件时长分布：")
                for group, count in stats['duration_groups'].items():
                    print(f"  {group}：{count} 件")
                print("-"*60)
            
            elif choice == '5':
                # 操作员统计
                stats = self.statistics_service.get_operator_statistics()
                
                print(f"\n操作员统计（共 {stats['total_operators']} 位操作员）：")
                print("-"*80)
                print(f"{'操作员':<15} {'入库':<8} {'出库':<8} {'遗失':<8} {'效率':<10}")
                print("-"*80)
                
                for item in stats['operator_statistics']:
                    print(f"{item['operator']:<15} {item['incoming']:<8} {item['outgoing']:<8} {item['lost']:<8} {item['efficiency']}%")
                
                print("-"*80)
            
            elif choice == '6':
                # 导出完整统计
                print("\n正在生成完整统计报表...")
                report = self.statistics_service.export_statistics()
                
                print(f"\n统计报表已生成（生成时间：{report['generated_at']}）")
                print("\n报表概要：")
                print(f"  基本统计 - 总快递：{report['basic']['total_express']} 件")
                print(f"  周统计 - 入库：{report['weekly']['total_incoming']} 件，出库：{report['weekly']['total_outgoing']} 件")
                print(f"  月统计 - 入库：{report['monthly']['total_incoming']} 件，出库：{report['monthly']['total_outgoing']} 件")
                print(f"  效率统计 - 平均取件时长：{report['efficiency']['avg_pickup_days']} 天")
                print(f"  操作员统计 - 共 {report['operators']['total_operators']} 位操作员")
            
            else:
                print("无效的选择！")
        
        except Exception as e:
            print(f"\n统计失败：{e}")
        
        input("\n按回车键继续...")
    
    def batch_operations(self):
        """批量操作"""
        self.clear_screen()
        print("\n" + "="*60)
        print("               批量操作")
        print("="*60 + "\n")
        
        print("请选择批量操作类型：")
        print("1. 批量入库")
        print("2. 批量取件")
        print("0. 返回主菜单")
        
        choice = input("\n请选择：").strip()
        
        if choice == '0':
            return
        
        try:
            if choice == '1':
                # 批量入库
                print("\n批量入库模式")
                print("请逐行输入快递信息，每行格式：快递单号,收件人姓名,联系电话,柜号（可选）")
                print("输入 'done' 完成输入，输入 'q' 取消\n")
                
                express_list = []
                line_num = 1
                
                while True:
                    line = input(f"第 {line_num} 条：").strip()
                    
                    if line.lower() == 'q':
                        print("\n已取消批量入库。")
                        input("按回车键继续...")
                        return
                    
                    if line.lower() == 'done':
                        break
                    
                    if not line:
                        continue
                    
                    # 解析输入
                    parts = [p.strip() for p in line.split(',')]
                    
                    if len(parts) < 3:
                        print("格式错误！请使用：快递单号,收件人姓名,联系电话,柜号（可选）")
                        continue
                    
                    express_info = {
                        'express_number': parts[0],
                        'recipient_name': parts[1],
                        'recipient_phone': parts[2],
                        'cabinet_number': parts[3] if len(parts) > 3 else '',
                        'operator': self.current_operator
                    }
                    
                    express_list.append(express_info)
                    line_num += 1
                
                if not express_list:
                    print("\n没有输入任何快递信息。")
                    input("按回车键继续...")
                    return
                
                # 确认入库
                confirm = input(f"\n确定要批量入库 {len(express_list)} 件快递吗？（y/n）：").strip().lower()
                if confirm != 'y':
                    print("\n已取消批量入库。")
                    input("按回车键继续...")
                    return
                
                # 执行批量入库
                print("\n正在执行批量入库...")
                registered = self.express_manager.batch_register_express(express_list)
                
                print(f"\n批量入库完成！成功 {len(registered)} 件。")
                
                if registered:
                    print("\n成功入库的快递：")
                    print("-"*60)
                    print(f"{'快递单号':<20} {'收件人':<10} {'取件码':<8}")
                    print("-"*60)
                    for express in registered:
                        print(f"{express.express_number:<20} {express.recipient_name:<10} {express.pickup_code:<8}")
                    print("-"*60)
            
            elif choice == '2':
                # 批量取件
                print("\n批量取件模式")
                print("请逐行输入取件码，每行一个")
                print("输入 'done' 完成输入，输入 'q' 取消\n")
                
                pickup_codes = []
                line_num = 1
                
                while True:
                    code = input(f"第 {line_num} 个取件码：").strip().upper()
                    
                    if code.lower() == 'q':
                        print("\n已取消批量取件。")
                        input("按回车键继续...")
                        return
                    
                    if code.lower() == 'done':
                        break
                    
                    if not code:
                        continue
                    
                    pickup_codes.append(code)
                    line_num += 1
                
                if not pickup_codes:
                    print("\n没有输入任何取件码。")
                    input("按回车键继续...")
                    return
                
                # 确认取件
                confirm = input(f"\n确定要批量取件 {len(pickup_codes)} 件快递吗？（y/n）：").strip().lower()
                if confirm != 'y':
                    print("\n已取消批量取件。")
                    input("按回车键继续...")
                    return
                
                # 执行批量取件
                print("\n正在执行批量取件...")
                picked = self.express_manager.batch_pickup(pickup_codes, self.current_operator)
                
                print(f"\n批量取件完成！成功 {len(picked)} 件。")
                
                if picked:
                    print("\n成功取件的快递：")
                    print("-"*60)
                    print(f"{'快递单号':<20} {'收件人':<10} {'取件码':<8}")
                    print("-"*60)
                    for express in picked:
                        print(f"{express.express_number:<20} {express.recipient_name:<10} {express.pickup_code:<8}")
                    print("-"*60)
            
            else:
                print("无效的选择！")
        
        except Exception as e:
            print(f"\n批量操作失败：{e}")
        
        input("\n按回车键继续...")


def main():
    """主函数"""
    try:
        system = ExpressDeliverySystem()
        system.main_menu()
    except Exception as e:
        print(f"\n系统启动失败：{e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
