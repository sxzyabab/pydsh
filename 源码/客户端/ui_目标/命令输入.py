'把 /goal 的 command/run 收成独立的聊天节点'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from .异常 import 目标错误

__all__=['目标命令','目标命令输入定义']

目标命令='goal'#这条投影认的命令名


@数据类(frozen=True)
class 命令输入状态:
    '一次 /goal 命令运行留下的折叠状态。可见命令行已去掉参数尾随空白'
    命令标识:str
    序号:int
    时刻:int
    文本:str

    def 转聊天节点(自身,键:object,标识:object,位置:object)->dict:
        '交回聊天节点。锚在这条命令稍前，位置缺了用 unresolved'
        return {#聊天节点
            'key':键,#节点键
            'kind':'command-input',#命令输入
            'id':标识,#身份
            'target':'chat',#聊天面
            'anchorSeq':自身.序号-0.1,#锚在 command/run 稍前
            'location':位置,#位置
            'visibility':'visible',#可见
            'data':{#视图载荷
                'commandId':自身.命令标识,#命令身份
                'text':自身.文本,#可见命令行
                'time':自身.时刻,#时刻
            },#载荷结束
        }#节点结束

    @classmethod
    def 从运行事件(类,事件:dict)->命令输入状态:
        '从 command/run 事件造状态。参数缺席当空串，尾随空白去掉'
        数据=事件['data']
        参数=数据['args'] if 'args' in 数据 and 数据['args'] is not None else ''
        return 类(
            命令标识=数据['commandId'],
            序号=事件['seq'],
            时刻=事件['time'],
            文本='/'+数据['name']+参数.rstrip(),
        )


class 命令输入节点:
    '会话节点定义的四个回调。只有 /goal 的 command/run 才开节点'

    @staticmethod
    def 匹配事件(事件:dict)->dict|None:
        '不是 /goal 的 command/run 就不认'
        if 事件['type']!='command/run':#不是命令运行
            return None#不认
        if 事件['data']['name']!=目标命令:#不是 goal
            return None#不认
        return {'id':str(事件['data']['commandId']),'role':'start'}#开节点

    @staticmethod
    def 起始(上下文:dict,匹配结果:dict,读者:object=None)->命令输入状态:
        '开节点必须是 command/run，可见文本去掉参数尾随空白'
        事件=匹配结果['event']#命中的事件
        if 事件['type']!='command/run':#不是命令运行
            raise 目标错误('目标命令输入只能由 command/run 开启')#起始类型不对
        return 命令输入状态.从运行事件(事件)

    @staticmethod
    def 更新(上下文:dict,匹配项:object=None)->object:
        '没有后续折叠，状态原样留下'
        return 上下文['state']#原状态

    @staticmethod
    def 建视图节点(上下文:dict)->dict|None:
        '没有状态就不发表。位置缺了用 unresolved'
        状态=上下文['state']#折叠状态
        if 状态 is None:#还没有
            return None#不发表
        起始匹配=上下文.get('start')#起始匹配
        位置={'kind':'unresolved'}#未解析，起始没给位置时用它
        if 起始匹配 is not None and 'location' in 起始匹配:#有位置
            位置=起始匹配['location']#沿用
        return 状态.转聊天节点(上下文['key'],上下文['id'],位置)


目标命令输入定义={#会话节点定义
    'kind':'goal-command-input',#本贡献 kind
    'target':'chat',#投到聊天面
    'match':命令输入节点.匹配事件,#匹配
    'start':命令输入节点.起始,#起始
    'update':命令输入节点.更新,#更新
    'buildViewNode':命令输入节点.建视图节点,#建视图
}#定义结束
