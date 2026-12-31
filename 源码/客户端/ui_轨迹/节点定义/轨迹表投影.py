'轨迹自己的事件到账本视图转换。聊天列另有一份，互不调用'
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass
lazy from ..支撑.轨迹记录 import 助手块

__all__=[
    '消息出处','轨迹投影工具','已知表单','空待处理',
]

已知表单=('instructions','catalog','snapshot','notice','relay','recall')#结构上认得的 form

空待处理={'kind':'snapshot','ids':[]}#还没有拼接


@dataclass(frozen=True)
class 消息出处:
    '一条上下文消息在行上的角色与生产者标签'
    角色:str
    标签:str|None=None


class 轨迹投影工具:
    '耐久消息来源、助手内容块与失败事实到轨迹值对象的转换'
    @staticmethod
    def 记录对象(值:object)->dict|None:
        '普通对象；数组与标量不是'
        if isinstance(值,dict):
            return 值
        return None

    @staticmethod
    def 读字符串(记录:dict,键:str)->str|None:
        '非空字符串，否则 None'
        值=记录.get(键)
        if isinstance(值,str) and len(值)>0:
            return 值
        return None

    @staticmethod
    def 收集(来源:dict,成员:str,字段:str)->list:
        '从对象列表里按字段收集不重复的非空字符串'
        列表=来源.get(成员)
        if not isinstance(列表,list):
            return []
        见过=[]
        for 项 in 列表:
            记录=轨迹投影工具.记录对象(项)
            值=None if 记录 is None else 轨迹投影工具.读字符串(记录,字段)
            if 值 is not None and 值 not in 见过:
                见过.append(值)
        return 见过

    @staticmethod
    def 拼接名(名称列表:list)->str|None:
        '有名字才用逗号接上'
        if len(名称列表)>0:
            return ', '.join(名称列表)
        return None

    @staticmethod
    def 上下文表单(来源:object)->str|None:
        '从耐久消息来源读轨迹认得的呈现表单；不认得则为 None'
        记录=轨迹投影工具.记录对象(来源)
        表单=None if 记录 is None else 轨迹投影工具.读字符串(记录,'form')
        if 表单 is not None and 表单 in 已知表单:
            return 表单
        return None

    @staticmethod
    def 上下文出处(来源:object)->消息出处:
        '把耐久消息来源投影成行上的角色和生产者标签'
        记录=轨迹投影工具.记录对象(来源)
        种类=None if 记录 is None else 轨迹投影工具.读字符串(记录,'kind')
        if 记录 is None or 种类 is None:
            return 消息出处(角色='inject')
        if 种类=='session-reference':
            标签=轨迹投影工具.拼接名(轨迹投影工具.收集(记录,'references','label'))
            return 消息出处(角色='recall',标签=标签 or 种类)
        if 种类=='agent-instructions':
            标签=轨迹投影工具.拼接名(轨迹投影工具.收集(记录,'changes','path'))
            return 消息出处(角色='inject',标签=标签 or 种类)
        if 种类=='skill-invocation':
            return 消息出处(角色='inject',标签=轨迹投影工具.读字符串(记录,'name') or 种类)
        return 消息出处(角色='inject',标签=种类)#未知生产者仍显示耐久 kind

    @staticmethod
    def 转助手块(块:object)->助手块:
        '把一块定稿助手内容收成变体'
        return 助手块.从线块(块)

    @staticmethod
    def 转助手块列表(内容:tuple|list)->tuple:
        '按源顺序分类定稿助手内容'
        return 助手块.列(内容)

    @staticmethod
    def 展示失败(失败:object)->dict:
        '把耐久失败收成可放进界面状态的字段。AUTH 不保留原文'
        if not isinstance(失败,dict):
            return {'message':str(失败)}
        码=失败.get('code') if isinstance(失败.get('code'),str) else None
        if 码=='AUTH':
            return {'code':码,'message':''}
        消息=失败.get('message')
        if not isinstance(消息,str):
            消息=json.dumps(失败,ensure_ascii=False)#与上游 JSON.stringify 相同，循环引用时抛出
        if 码 is None:
            return {'message':消息}
        return {'code':码,'message':消息}

    @staticmethod
    def 是否令牌增量(块:object)->bool:
        '流式块是否带可见模型输出，用来记首 token 时间'
        类型=块.get('type') if isinstance(块,dict) else None
        if 类型 in ('text-delta','reasoning-delta'):
            return 块.get('text')!=''
        if 类型=='tool-call-delta':
            return 块.get('argumentsDelta')!='' or 块.get('name') is not None
        return False
