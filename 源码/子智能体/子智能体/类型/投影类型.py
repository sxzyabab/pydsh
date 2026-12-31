'会话投影视图：名录条目、计时与身份。进程内只传这些对象，线协议字典只在转字典出现'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=[
    '名录条目','计时活动','计时投影','身份投影',
]


@数据类(frozen=True)
class 名录条目:
    '父名录里的一条直接子发现事实'
    标识:str
    创建于:int
    模式:str
    标签:str|None=None
    名字:str|None=None

    def 转字典(自身)->dict:
        '写成客户端可见的名录行。缺席的可选字段省略'
        行={'id':自身.标识,'createdAt':自身.创建于,'mode':自身.模式}
        if 自身.标签 is not None:
            行['label']=自身.标签
        if 自身.名字 is not None:
            行['name']=自身.名字
        return 行

    @classmethod
    def 从原始(类,数据:dict)->名录条目:
        '从线协议名录行读出一条。只在观察投影边界用'
        if type(数据) is not dict:
            raise TypeError('名录条目必须是对象')
        return 类(
            数据['id'],数据['createdAt'],数据['mode'],
            数据['label'] if 'label' in 数据 else None,
            数据['name'] if 'name' in 数据 else None,
        )


@数据类(frozen=True)
class 计时活动:
    '当前未到达 turn/end 的开放回合切片'
    起点:int
    截止:int

    def 转字典(自身)->dict:
        '写成线协议活动区间'
        return {'since':自身.起点,'through':自身.截止}

    @classmethod
    def 从原始(类,数据:dict)->计时活动:
        '从线协议活动区间读出'
        return 类(数据['since'],数据['through'])


@数据类(frozen=True)
class 计时投影:
    '一份有描述符的子会话的耐久活动回合计时'
    结算毫秒:int
    活动:计时活动|None=None

    def 转字典(自身)->dict:
        '写成线协议计时视图。没有开放区间时省略 active'
        视图={'settledMs':自身.结算毫秒}
        if 自身.活动 is not None:
            视图['active']=自身.活动.转字典()
        return 视图

    @classmethod
    def 从原始(类,数据:dict)->计时投影:
        '从线协议计时视图读出'
        活动=None
        if 'active' in 数据 and 数据['active'] is not None:
            活动=计时活动.从原始(数据['active'])
        return 类(数据['settledMs'] if 'settledMs' in 数据 else 0,活动)


@数据类(frozen=True)
class 身份投影:
    '从 subagent/descriptor 折叠出的耐久模式与标签'
    模式:str
    序号:int
    标签:str|None=None

    def 转字典(自身)->dict:
        '写成线协议身份。没有标签时省略 label'
        身份={'mode':自身.模式,'seq':自身.序号}
        if 自身.标签 is not None:
            身份['label']=自身.标签
        return 身份

    @classmethod
    def 从原始(类,数据:dict)->身份投影:
        '从线协议身份读出'
        return 类(
            数据['mode'],数据['seq'],
            数据['label'] if 'label' in 数据 else None,
        )
