'持久模型选择意图与请求使用投影'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ....工具.值 import 解析数据类,字段
lazy from ..异常 import 会话控制器错误
lazy from ....会话.会话投影 import 投影定义
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ....内核.会话 import 会话事件

__all__=['模型选择','模型选择状态','模型选择投影工具']

@解析数据类(错误=会话控制器错误)
class 模型选择:
    '一条精确提供方与模型的会话选择，推理力度缺席时为 None'
    提供方:str=字段(键名='provider',最小长度=1)
    模型:str=字段(键名='model',最小长度=1)
    推理力度:str|None=字段(键名='reasoningEffort',默认值=None)

@解析数据类(错误=会话控制器错误)
class 模型选择状态:
    '持久投影保存的最近请求选择与待生效选择'
    上次使用:模型选择|None=字段(键名='lastUsed')
    待定:模型选择|None=字段(键名='pending')

    def 应用选择(自身,选择:模型选择)->模型选择状态:
        '用户选择写入待定；与待定相同则状态不变'
        if 自身.待定==选择:
            return 自身
        return 模型选择状态(自身.上次使用,选择)

    def 应用请求头(自身,选择:模型选择)->模型选择状态:
        '请求头写下最近使用，与待定相同时清掉待定'
        待定=None if 自身.待定==选择 else 自身.待定
        if 自身.上次使用==选择 and 待定 is 自身.待定:
            return 自身
        return 模型选择状态(选择,待定)

    def 组视图字典(自身)->dict:
        '线上视图：next 优先待定，否则最近使用'
        下次=自身.待定 if 自身.待定 is not None else 自身.上次使用
        return {
            'lastUsed':自身.上次使用.转字典() if 自身.上次使用 is not None else None,
            'next':下次.转字典() if 下次 is not None else None,
        }

class 模型选择投影工具:
    'modelSelection 投影单元的登记、折叠与线上视图'

    @staticmethod
    def 初值()->dict:
        '投影初值'
        return 模型选择状态(None,None).转字典()

    @staticmethod
    def 应用(状态:dict,事件:会话事件)->dict:
        '按事件推进 durable modelSelection。状态与事件为边界 dict'
        类型=事件.类型
        if 类型=='model/selection':
            数据=事件.数据
            选择字段=数据
            if isinstance(数据,dict):
                选择字段={键:数据[键] for 键 in ('provider','model','reasoningEffort') if 键 in 数据}
            当前=模型选择状态.解析(状态)
            下一=当前.应用选择(模型选择.解析(选择字段))
        elif 类型=='request/header':
            配置=事件.数据['header']['config']
            选择字段=配置
            if isinstance(配置,dict):
                选择字段={键:配置[键] for 键 in ('provider','model','reasoningEffort') if 键 in 配置}
            当前=模型选择状态.解析(状态)
            下一=当前.应用请求头(模型选择.解析(选择字段))
        else:
            return 状态
        if 下一==当前:
            return 状态
        return 下一.转字典()

    @staticmethod
    def 视图(状态:dict)->dict:
        '线上视图，状态为边界 dict'
        return 模型选择状态.解析(状态).组视图字典()

    @staticmethod
    def 安装(上下文:上下文):
        '在 sessionProjections 注册 modelSelection 列'
        上下文.sessionProjections.登记(投影定义(
            'modelSelection',2,None,模型选择投影工具.初值,模型选择投影工具.应用,模型选择投影工具.视图,
        ))
