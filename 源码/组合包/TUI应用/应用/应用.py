'''应用层。订阅、取服务、会话动作、采集与帧循环都从这里被驱动'''
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
import time
from collections import deque
from ....内核.智能体 import 模型选择工具
from ..绘制.视觉 import 色彩
from ..模型.块 import 显示密度
from ..模型.对话视图 import 对话视图
from ..模型.浮层栈 import 浮层栈
from ..模型.列表游标 import 列表游标
from ..模型.收件箱 import 收件箱
from ..平台.终端 import 终端
from ..组件.左栏 import 会话行
from .采集器 import 采集器
from .审批 import 审批台
from .应用事件面 import 应用事件面
from .应用会话面 import 应用会话面
from .应用键位面 import 应用键位面
from .应用鼠标面 import 应用鼠标面
from .应用绘制面 import 应用绘制面
if 仅类型检查:
    from 组合包.嵌入式 import 嵌入树

__all__=['应用']

class 应用(应用事件面, 应用会话面, 应用键位面, 应用鼠标面, 应用绘制面):
    '一次 TUI 运行的全部状态与动作。行为分散在 事件面/会话面/键位面/鼠标面/绘制面'
    def __init__(自身,树:嵌入树,智能体:object,命令服务:object|None=None):
        '从给定智能体建第一份视图'
        # 树、终端与显示密度
        自身.树=树
        自身.命令服务=命令服务
        自身.终端=终端()
        自身.色彩=色彩.从环境()
        自身.密度=显示密度()
        # 视图、收件箱、浮层与左右栏
        自身.视图表={}
        自身.收件箱=收件箱()
        自身.浮层=浮层栈()
        自身.审批台=审批台(自身.收件箱,自身.会话标题)
        自身.采集=采集器()
        自身.左栏游标=列表游标(会话行.键)
        自身.右栏页=0
        自身.左开=False
        自身.右开=False
        # 焦点、事件队列与退出标记
        自身.焦点='撰写器'
        自身.队列=deque()
        自身.退订=[]
        自身.要退出=False
        自身.要重启=False
        # 通知、重绘节拍与会话缓存
        自身.通知文本=''
        自身.通知级别='信息'
        自身.通知到=0.0
        自身.故障文本=''
        自身.脏=True
        自身.粘贴中=False
        自身.已弹过=set()
        自身.响铃表={}
        自身._标题缓存={}
        自身._会话行缓存=[]
        自身._左栏命中=[]
        自身._右栏命中=[]
        自身._右栏面板命中=[]
        自身._上次会话刷新=0.0
        自身._上次画=0.0
        自身._活动号=智能体.session.id
        自身._左栏待对齐=True
        自身._布局=None
        自身._拖选中=False
        自身._工作区挂接告警=False
        自身.视图表[自身._活动号]=对话视图(智能体,自身.会话标题(自身._活动号),自身.密度)
        模型选择工具.选择持有(智能体)

    def 服务(自身,名:str)->object|None:
        '取树上服务；树为空交回 None'
        return None if 自身.树 is None else 自身.树.取服务(名)

    def 会话标题(自身,会话号:object)->str:
        '取会话标题；取不到用会话号前八位'
        if 会话号 is None:
            return '（无会话）'
        if 会话号 in 自身._标题缓存:
            return 自身._标题缓存[会话号]
        查询=自身.服务('sessionQuery')
        标题=None
        if 查询 is not None:
            快照=查询.读取标题(会话号)
            标题=快照.标题 if 快照 is not None else None
            if not 标题:
                会话记录=查询.读取会话(会话号)
                for 事件 in 会话记录.事件:
                    数据=事件.数据
                    if 事件.类型!='user/message':
                        continue
                    来源=数据['source'] if 'source' in 数据 else None
                    if type(来源) is not dict or 'kind' not in 来源 or 来源['kind']!='user':
                        continue
                    文本=' '.join(块['text'] for 块 in 数据['content'] if 块['type']=='text').strip()
                    if 文本!='':
                        标题=文本.splitlines()[0]
                        break
        if not 标题:
            return '未命名'
        自身._标题缓存[会话号]=标题
        return 标题

    @property
    def 活动(自身)->对话视图:
        '当前会话视图'
        return 自身.视图表[自身._活动号]

    def 通知(自身,文本:str,级别:str='信息'):
        '状态栏提示。错误停在状态栏直到下一轮开始，不进转录'
        自身.通知文本=文本
        自身.通知级别=级别
        自身.通知到=float('inf') if 级别=='错误' else time.monotonic()+3.0
        if 级别=='错误':
            自身.记故障(文本)
        自身.脏=True

    def 记故障(自身,文本:str):
        '记下最近一次故障的完整文本，供 Ctrl+X 复制'
        自身.故障文本=文本
