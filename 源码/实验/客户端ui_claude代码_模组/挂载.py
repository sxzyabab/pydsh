'浏览器登记模组条带：Remote 流放进存储，停靠条目负责按下'
from __future__ import annotations
import threading#观看流在线程里读，不挡住登记
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from . import 条带 as 条带模块
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ..claude代码_模组 import 表面快照

__all__=['登记界面']

线程类=threading.Thread
锁类=threading.Lock


class 条带存储:
    '这一会话的画面快照。变化走 context 广播'
    def __init__(自身,上下文:上下文,会话号:str):
        '从空画面开始。事实名对全部会话是同一个，会话号进载荷'
        自身.上下文=上下文
        自身.会话号=会话号
        自身.快照=None
        自身.锁=锁类()#观看线程和页面都会碰

    def 设置(自身,下一个:表面快照):
        '替换画面并广播'
        with 自身.锁:#和读互斥
            自身.快照=下一个
        自身.上下文.广播(条带模块.条带变了,自身.会话号)

    def 读快照(自身)->表面快照|None:
        '当前画面。两次变化之间是同一个对象'
        with 自身.锁:#和设置互斥
            return 自身.快照


def 获取智能体(上下文:上下文,会话号:str)->object:
    '把会话号解析成这一棵树上的智能体'
    结果=上下文.sessionController.解析智能体(会话号)
    if isinstance(结果,dict) and 'agent' in 结果:#活的或恢复后的
        return 结果['agent']
    if isinstance(结果,dict) and 'error' in 结果:#拒绝
        raise 结果['error']
    raise RuntimeError('claude-code-mods band: session '+str(会话号)+' has no agent')


def 登记界面(上下文:上下文):
    '为每个会话保持一条条带流'
    观看表={}#会话号到观看
    观看锁=锁类()#流结束和打开会同时碰
    def 提供清理()->可调用:
        '插件释放时拆掉全部观看'
        def 清理():
            '摘掉观看表。已经在读的流继续到自己结束'
            with 观看锁:
                观看表.clear()
        return 清理
    上下文.副作用(提供清理,'client-ui-claude-code-mods: band watches')#卸插件时停流
    def 获取观看(会话号:str)->dict:
        '没有就新开一条。流结束就丢掉，下次再开'
        with 观看锁:
            现有观看=观看表.get(会话号)
            if 现有观看 is not None:
                return 现有观看
            存储=条带存储(上下文,会话号)
            句柄=上下文.claudeCodeMods.观看条带(获取智能体(上下文,会话号),None)
            本条观看={'存储':存储}#先占住，线程结束时按这份认
            def 结束():
                '流结束且仍是这一条才删掉'
                with 观看锁:
                    if 观看表.get(会话号) is 本条观看:
                        del 观看表[会话号]
            def 消费():
                '快照写进存储。流失败记一条警告'
                try:
                    for 画面 in 句柄:
                        存储.设置(画面)
                except Exception as 错误:
                    原文=getattr(错误,'message',None)#页面错误常有 message
                    if not isinstance(原文,str):
                        原文=str(错误)
                    上下文.日志.警告(
                        f'claude-code-mods band: watch of {会话号} ended: {原文}'
                    )
                finally:
                    结束()
            观看表[会话号]=本条观看#先入表再启动
            线程=线程类(target=消费,daemon=True)
            线程.start()
            return 本条观看
    def 注入(会话号:str,*位置参数:object)->dict:
        '这一会话的画面和按下'
        try:
            观看=获取观看(会话号)
        except Exception as 错误:
            上下文.日志.警告('claude-code-mods band: session '+str(会话号)+' has no agent: '+str(错误))
            存储=条带存储(上下文,会话号)
            def 空按下(*参数:object):
                '还没有智能体，按下无画面'
                return None
            按下=空按下
        else:
            存储=观看['存储']
            def 真按下(代数:int|None,动作号:str):
                '按下后用返回的画面替换存储。失败则抛出'
                画面=上下文.claudeCodeMods.按下条带(获取智能体(上下文,会话号),代数,动作号)#同步等宿主
                获取观看(会话号)['存储'].设置(画面)
            按下=真按下
        return {'条带':存储,'press':按下}
    def 挂条带()->可调用:
        '输入停靠上的条带'
        return 上下文.slots.register({
            'name':'conversation.input.dock',
            'id':'claude-code-mods',
            'order':20,
            'inject':注入,
        },条带模块.条带)
    上下文.slots.inject('conversation.input.dock',挂条带)#声明出现后登记
