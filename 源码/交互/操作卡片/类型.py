'''每种操作共用的卡片提案、已记录决定和视图。

进程内传这些对象。投影检查点与界面线路值在边界上转字典，键名保持线协议原样。
声明合并没有运行时：消息来源 kind=action-cards；插件记录 plugin:action-cards/decision；投影键 actionCards。
'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类

__all__=['操作卡片提案','操作卡片决定','操作卡片视图']


@数据类(frozen=True)
class 操作卡片提案:
    '一次成功的 propose_action 收进的卡片'
    调用标识:str
    轮次:int
    动作:str
    标题:str
    简介:str
    细节:dict

    @classmethod
    def 从原始(类,数据:dict)->操作卡片提案:
        '从检查点或线路字典读出提案'
        return 类(数据['callId'],数据['turn'],数据['action'],数据['title'],数据['brief'],数据['details'])

    def 转字典(自身)->dict:
        '写成线路字典'
        return {
            'callId':自身.调用标识,'turn':自身.轮次,'action':自身.动作,
            'title':自身.标题,'brief':自身.简介,'details':自身.细节,
        }


@数据类(frozen=True)
class 操作卡片决定:
    '一张卡片的最新状态。replaced 由日志推导，不单独记录'
    调用标识:str
    动作:str
    阶段:str
    数据:dict|None=None

    @classmethod
    def 从原始(类,数据:dict)->操作卡片决定:
        '从检查点或线路字典读出决定'
        附加=数据['data'] if 'data' in 数据 else None
        return 类(数据['callId'],数据['action'],数据['phase'],附加)

    def 转字典(自身)->dict:
        '写成线路字典。没有附加数据时省略该键'
        结果={'callId':自身.调用标识,'action':自身.动作,'phase':自身.阶段}
        if 自身.数据 is not None:
            结果['data']=自身.数据
        return 结果


@数据类(frozen=True)
class 操作卡片视图:
    '当前打开会话的提案和决定，按调用标识索引，不进会话摘要'
    提案:tuple
    决定:tuple

    @classmethod
    def 从原始(类,数据:dict)->操作卡片视图:
        '从检查点视图字典读出'
        提案=[]
        for 一项 in 数据['proposals'].values():
            提案.append(操作卡片提案.从原始(一项))
        决定=[]
        for 一项 in 数据['decisions'].values():
            决定.append(操作卡片决定.从原始(一项))
        return 类(tuple(提案),tuple(决定))

    def 转字典(自身)->dict:
        '写成线路字典'
        提案表={}
        for 一项 in 自身.提案:
            提案表[一项.调用标识]=一项.转字典()
        决定表={}
        for 一项 in 自身.决定:
            决定表[一项.调用标识]=一项.转字典()
        return {'proposals':提案表,'decisions':决定表}

    def 提案于(自身,调用标识:str)->操作卡片提案|None:
        '按调用标识取提案，没有则为 None'
        for 一项 in 自身.提案:
            if 一项.调用标识==调用标识:
                return 一项
        return None

    def 决定于(自身,调用标识:str)->操作卡片决定|None:
        '按调用标识取决定，没有则为 None'
        for 一项 in 自身.决定:
            if 一项.调用标识==调用标识:
                return 一项
        return None
