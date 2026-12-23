'可选的请求时钟上下文。读数是写入会话的采样时间文本，投影记下上次消息时刻与上次注入时刻'
from __future__ import annotations
from collections.abc import Callable as 可调用
from typing import TYPE_CHECKING as 仅类型检查
from dataclasses import dataclass as 数据类,replace as 替换
from zoneinfo import ZoneInfoNotFoundError as 时区未找到
from ...基础设施.通用工具 import 当前毫秒
from ...基础设施.通用工具 import 紧凑json编码
from ...基础设施.通用工具 import 是否整值数
from ...依赖.schemastery import 字符串字段,数字字段
from ...模型后端.llm import 消息工具
from ...会话.会话投影 import 投影定义
from . import (
    异常,
    时间戳,
    请求时区,
)
from .异常 import 时间戳错误,时间上下文错误
from .时间戳 import 时间戳格式化器
from .请求时区 import 浏览器时区策略工具,唯一浏览器时区
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from ...内核.会话 import 会话事件
    from ...内核.作用域 import 作用域载体

包名='@deepseek-ai/dsh-time-context'
配置={#插件装载器按这张 schemastery 字段表校验外部配置
    'timeZone':字符串字段(),
    'refreshIntervalMs':数字字段(),
}

@数据类(frozen=True)
class 时间上下文配置:
    '插件配置：回退展示时区与两次注入之间的最小毫秒间隔，两者都可缺'
    时区:str|None
    刷新间隔毫秒:int|None

    @classmethod
    def 从原始(类,原始:dict|None)->时间上下文配置:
        '把外部配置字典读成值对象。刷新间隔不是非负整数时插件加载即失败'
        if 原始 is None:
            原始={}
        时区=原始['timeZone'] if 'timeZone' in 原始 else None
        刷新间隔毫秒=原始['refreshIntervalMs'] if 'refreshIntervalMs' in 原始 else None
        if 刷新间隔毫秒 is not None and (not 是否整值数(刷新间隔毫秒) or 刷新间隔毫秒<0):
            raise TypeError('time-context：refreshIntervalMs 必须是非负整数，实际得到 '
                +str(刷新间隔毫秒))
        return 类(时区,刷新间隔毫秒)

@数据类(frozen=True)
class 时间上下文状态:
    '时钟投影的三个时刻：最近一条模型可见消息、最近一次注入、本回合最近一次注入'
    上次消息时刻:int|None
    上次注入时刻:int|None
    本回合上次注入时刻:int|None

    @classmethod
    def 初始(类)->时间上下文状态:
        '投影初值：三个时刻都还没有'
        return 类(None,None,None)

    @classmethod
    def 从原始(类,原始:dict)->时间上下文状态:
        '把检查点里的状态字典读成值对象'
        return 类(原始['lastMessageTime'],
            原始['lastInjectionTime'],
            原始['lastTurnInjectionTime'],)

    def 转字典(自身)->dict:
        '按会话投影检查点的键写回'
        return {'lastMessageTime':自身.上次消息时刻,
            'lastInjectionTime':自身.上次注入时刻,
            'lastTurnInjectionTime':自身.本回合上次注入时刻,}

    def 按事件推进(自身,事件:会话事件)->时间上下文状态:
        '回合开合清掉本回合注入时刻，模型可见消息推进消息时刻，本插件注入另记两个时刻'
        种类=事件.类型
        if 种类=='turn/start' or 种类=='turn/end':
            if 自身.本回合上次注入时刻 is None:
                return 自身
            return 替换(自身,本回合上次注入时刻=None)
        if 种类=='user/message':
            出处=事件.数据['source'] if 'source' in 事件.数据 else None
            本插件=isinstance(出处,dict) and 出处['kind']=='time-context'
            下一=自身 if 自身.上次消息时刻==事件.时间戳 else 替换(自身,上次消息时刻=事件.时间戳)
            if not 本插件:
                return 下一
            return 替换(下一,上次注入时刻=事件.时间戳,本回合上次注入时刻=事件.时间戳)
        if 种类=='assistant/message' or 种类=='tool/result':
            if 自身.上次消息时刻==事件.时间戳:
                return 自身
            return 替换(自身,上次消息时刻=事件.时间戳)
        return 自身

class 时间上下文投影:
    '时钟投影在会话投影注册表上的声明：检查点状态是落盘记录，出入都在这里换回 dict'
    键='timeContext'
    版本=2

    @staticmethod
    def 定义()->投影定义:
        '交给注册表的单元声明'
        return 投影定义(
            时间上下文投影.键,时间上下文投影.版本,None,时间上下文投影.初态,时间上下文投影.应用,
        )

    @staticmethod
    def 初态(_会话头:object|None=None,_继承事件数:object=0)->dict:
        '空日志的检查点状态。两个形参对应注册表回调的固定签名'
        return 时间上下文状态.初始().转字典()

    @staticmethod
    def 应用(原始状态:dict,事件:会话事件)->dict:
        '折进一条事件。状态没变就交回同一个字典，注册表按引用判断是否需要重发视图'
        状态=时间上下文状态.从原始(原始状态)
        下一=状态.按事件推进(事件)
        return 原始状态 if 下一 is 状态 else 下一.转字典()

class 时间读数工具:
    '模型看到的时钟读数文本：经过时长的整秒拆分与整段措辞'
    @staticmethod
    def 格式化时长(经过毫秒:int)->str:
        '非负经过毫秒收成紧凑的整秒单位'
        秒数=int(max(0,经过毫秒)//1000)
        天数=秒数//86400
        秒数%=86400
        小时=秒数//3600
        秒数%=3600
        分钟=秒数//60
        秒数%=60
        片段=[]
        if 天数>0:
            片段.append(str(天数)+'d')
        if 小时>0:
            片段.append(str(小时)+'h')
        if 分钟>0:
            片段.append(str(分钟)+'m')
        片段.append(str(秒数)+'s')
        return ' '.join(片段)

    @staticmethod
    def 渲染(此刻:int,回合:object,步骤:object,先前:int|None,格式化器:时间戳格式化器,浏览器上下文:object)->str:
        '持久读数：采样时间、浏览器时区策略与距上一次基线的经过时长'
        经过='不可用' if 先前 is None else 时间读数工具.格式化时长(此刻-先前)
        基线='模型可见消息' if 步骤==1 else '步骤上下文'
        return ('准备回合 '+str(回合)+'、步骤 '+str(步骤)+' 时采样的时间：'
            +格式化器.格式化(此刻)+'\n'
            +浏览器时区策略工具.渲染(浏览器上下文)+'\n'
            +'距前一次'+基线+'已过去：'+经过+'。')

class 时间上下文插件:
    '读 timeZone 与 refreshIntervalMs，登记投影，并在预步骤追加时钟读数'
    依赖=['agents','sessionProjections']
    Config=配置

    def __init__(自身,上下文:上下文,配置值:dict):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '校验配置、登记投影，并挂上前置的预步骤监听'
        上下文=自身.上下文
        配置值=时间上下文配置.从原始(自身.配置值)
        try:
            回退格式化器=时间戳格式化器.从时区名(配置值.时区)
        except (时区未找到,时间戳错误,ValueError,KeyError,OSError) as 错误:
            if 配置值.时区 is None:
                消息='time-context：无法解析系统时区'
            else:
                消息='time-context：非法的 IANA timeZone '+紧凑json编码(配置值.时区)
            raise 时间上下文错误(消息) from 错误
        回退时区=回退格式化器.时区名
        格式化器表={回退时区:回退格式化器}
        上下文.sessionProjections.登记(时间上下文投影.定义())

        def 监听预步骤(派发对象:作用域载体,载荷:dict,下一步:可调用)->dict:
            '先让后续监听器决定。进入且未中止时，按本回合用户消息追加时钟读数'
            决策=下一步()
            if 决策['kind']=='reject':
                return 决策
            此刻=当前毫秒()
            智能体=载荷['agent']
            已存=上下文.sessionProjections.状态(智能体.session,时间上下文投影.键)
            if 已存 is None:
                状态=时间上下文状态.初始()
            else:
                状态=时间上下文状态.从原始(已存)
            if 配置值.刷新间隔毫秒 is not None and 配置值.刷新间隔毫秒>0:
                上次注入=状态.上次注入时刻
                if (上次注入 is not None and 此刻>=上次注入
                        and 此刻-上次注入<配置值.刷新间隔毫秒):
                    return 决策
            #过了刷新间隔才采样；步骤 1 用上次消息时刻，其后用本回合注入时刻
            步骤=载荷['step']
            回合=载荷['turn']
            if 步骤==1:
                先前=状态.上次消息时刻
            else:
                先前=状态.本回合上次注入时刻
            拟议=决策['messages'] if 'messages' in 决策 and 决策['messages'] is not None else []
            事件列表=list(智能体.session.events)
            起点=-1
            for 下标 in range(len(事件列表)-1,-1,-1):
                事件=事件列表[下标]
                if 事件.类型=='turn/start' and 事件.数据['turn']==回合:
                    起点=下标
                    break
            进入用户消息=[]
            #从本回合 turn/start 往后收集用户消息，用来选浏览器时区
            if 起点>=0:
                for 历史事件 in 事件列表[起点+1:]:
                    if 历史事件.类型=='user/message':
                        进入用户消息.append(历史事件.数据)
            浏览器=浏览器时区策略工具.推导(list(进入用户消息)+list(拟议))
            if isinstance(浏览器,唯一浏览器时区):
                选中时区=浏览器.时区
            else:
                选中时区=回退时区
            if 选中时区 in 格式化器表:
                格式化器=格式化器表[选中时区]
            else:
                格式化器=时间戳格式化器.从时区名(选中时区)
                格式化器表[选中时区]=格式化器
            文本=时间读数工具.渲染(此刻,回合,步骤,先前,格式化器,浏览器)
            送出=list(拟议)
            送出.append(消息工具.创建用户消息({
                'content':[{'type':'text','text':文本}],
                'source':{'kind':'time-context','form':'snapshot',
                    'sections':[{'name':'time-context','text':文本}]},
            }))
            return {'kind':'enter','messages':送出}

        上下文.监听('agent/pre-step',监听预步骤,{'前置':True})

__all__=['包名','时间上下文插件','配置']

default=时间上下文插件
