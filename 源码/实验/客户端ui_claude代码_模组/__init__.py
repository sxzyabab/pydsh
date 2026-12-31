'Claude Code 模组条带的宿主标记；浏览器条带由插件初始化时登记'
from __future__ import annotations
lazy import threading#观看流在线程里读，不挡住登记
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from . import 挂载,条带,样式_条带
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['挂载','条带','Claude代码模组界面插件']

线程类=threading.Thread
锁类=threading.Lock


class Claude代码模组界面插件:
    '登记条带到输入停靠。宿主画面流由本插件管理'
    依赖=['claudeCodeMods','sessionController','slots']#浏览器要的服务

    def __init__(自身,上下文:上下文,配置值:dict|None=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '为每个会话保持一条条带流'
        上下文=自身.上下文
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
                存储=挂载.条带存储(上下文,会话号)
                句柄=上下文.claudeCodeMods.观看条带(挂载.智能体工具.获取智能体(上下文,会话号),None)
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
                存储=挂载.条带存储(上下文,会话号)
                def 空按下(*参数:object):
                    '还没有智能体，按下无画面'
                    return None
                按下=空按下
            else:
                存储=观看['存储']
                def 真按下(代数:int|None,动作号:str):
                    '按下后用返回的画面替换存储。失败则抛出'
                    画面=上下文.claudeCodeMods.按下条带(挂载.智能体工具.获取智能体(上下文,会话号),代数,动作号)#同步等宿主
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
            },条带.条带)
        上下文.slots.inject('conversation.input.dock',挂条带)#声明出现后登记

default=Claude代码模组界面插件
