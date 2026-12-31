'''每个会话的允许主机、每台主机上次使用的目录，以及当前选择。

当前选择本身由工作目录服务记录；这里只补工作目录不拥有的那部分。'''
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from ...会话.会话投影 import 投影定义

__all__=[
    '主机不允许错误','本机','允许主机','允许主机工具',
    '允许主机记录类型','选择投影',
]

允许主机记录类型='plugin:exec-host-policy/allowed-hosts'#会话日志里承载允许主机的插件记录


class 主机不允许错误(Exception):
    '工具调用或目录移动要用一台会话不得使用的机器'
    def __init__(自身,消息:str):
        '记下被拒的机器与会话可用的机器'
        super().__init__(消息)
        自身.code='HOST_NOT_ALLOWED'
        自身.name='HostNotAllowedError'


@数据类(frozen=True)
class 本机:
    'dsh 所在的机器，调用使用会话的工作目录'
    种类:str='local'

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'kind':'local'}


@数据类(frozen=True)
class 允许主机:
    '一台执行宿主，以及其上解析相对路径的目录'
    标识:str
    目录:str
    种类:str='exec-host'

    def 转字典(自身)->dict:
        '写成线协议字典'
        return {'kind':'exec-host','id':自身.标识,'cwd':自身.目录}


本机实例=本机()#会话日志里没有记录时只有本机


class 允许主机工具:
    '允许主机项的同一性与落盘列表还原'
    @staticmethod
    def 同机(左:object,右:object)->bool:
        '两条允许主机项是否指同一台机器，忽略执行宿主的目录'
        if 左.种类=='local':
            return 右.种类=='local'
        return 右.种类=='exec-host' and 左.标识==右.标识

    @staticmethod
    def 收列表(原始:object)->tuple:
        '把落盘数组收成允许主机元组。至少要有一台'
        if not isinstance(原始,list) or len(原始)==0:
            raise ValueError('允许主机列表必须是非空数组')
        结果=[]
        for 项 in 原始:
            if not isinstance(项,dict):
                raise TypeError('允许主机项必须是对象')
            if 项['kind']=='local':
                结果.append(本机实例)
            else:
                结果.append(允许主机(项['id'],项['cwd']))
        结果=tuple(结果)
        for 下标,项 in enumerate(结果):
            if any(允许主机工具.同机(其他,项) for 其他 in 结果[:下标]):
                raise ValueError('允许主机列表里同一台机器出现了两次')
        return 结果


class 选择投影:
    '允许主机、每台机器上次的目录，以及当前选择'

    def __init__(自身,上下文:object):
        '登记投影'
        自身.上下文=上下文
        def 校验状态(状态:object)->dict:
            '每项都是目录表加可空列表'
            if not isinstance(状态,dict):
                raise TypeError('选择状态必须是对象')
            if not isinstance(状态['cwds'],dict):
                raise TypeError('cwds 必须是对象')
            列表=状态['allowed']
            if 列表 is not None:
                允许主机工具.收列表(列表)
            return 状态
        def 选择初态(会话头:object,继承事件数:object)->dict:
            '每个会话从「没有记录、没有目录」开始'
            return {'cwds':{},'allowed':None}
        def 选择应用(状态:dict,事件:object)->dict:
            '工作区根变更推进目录表，允许主机记录推进列表'
            if 事件.类型=='workspace-root/change':
                数据=事件.数据
                主机=数据['host'] if 'host' in 数据 else None
                if 主机 is None or 状态['cwds'].get(主机['id'])==主机['cwd']:
                    return 状态
                下一=dict(状态['cwds'])
                下一[主机['id']]=主机['cwd']
                return {'cwds':下一,'allowed':状态['allowed']}
            if 事件.类型!='plugin:exec-host-policy/allowed-hosts':
                return 状态
            数据=事件.数据
            if not isinstance(数据,dict) or 'hosts' not in 数据:
                return 状态#校验失败的记录被跳过，此前的列表继续生效
            try:
                列表=允许主机工具.收列表(数据['hosts'])
            except (KeyError,TypeError,ValueError):
                return 状态
            return {'cwds':状态['cwds'],'allowed':列表}
        def 选择视图(状态:dict)->dict|None:
            '宿主可见的投影。列表与目录都写出来'
            return {'cwds':dict(状态['cwds']),'allowed':None if 状态['allowed'] is None else [项.转字典() for 项 in 状态['allowed']]}
        上下文.sessionProjections.登记(投影定义(
            'execHostPolicy',3,校验状态,选择初态,选择应用,选择视图,None,
        ))

    def 允许(自身,会话:object)->tuple:
        '读该会话允许的主机。记录之前只有本机'
        状态=自身.上下文.sessionProjections.状态(会话,'execHostPolicy')
        列表=None if 状态 is None else 状态['allowed']
        return (本机实例,) if 列表 is None else 列表

    def 记录允许(自身,会话:object,主机列表:tuple):
        '写下完整列表，替换此前每一条记录'
        会话.追加(允许主机记录类型,{'hosts':[项.转字典() for 项 in 主机列表]})

    def 当前(自身,会话:object)->dict:
        '读该会话当前选择的机器。没有选择时是本机'
        工作目录=自身.上下文.获取服务('workingDirectory',False)
        if 工作目录 is not None:
            宿主=工作目录.宿主(会话)
            if 宿主 is not None:
                return 允许主机(宿主['id'],宿主['cwd'])
        return 本机实例

    def 设当前(自身,会话:object,主机:object):
        '记录选择。本机只记目录，执行宿主连目录一起记'
        工作目录=自身.上下文.获取服务('workingDirectory',False)
        if 工作目录 is None:
            return
        会话头=会话.header
        当前目录=会话头['cwd'] if 'cwd' in 会话头 else None
        if 主机.种类=='local':
            工作目录.设宿主(会话,当前目录,None)
        else:
            工作目录.设宿主(会话,当前目录,{'id':主机.标识,'cwd':主机.目录})

    def 主机目录(自身,会话:object,主机标识:str)->str|None:
        '读该会话在某台执行宿主上用的目录'
        当前=自身.当前(会话)
        if 当前.种类=='exec-host' and 当前.标识==主机标识:
            return 当前.目录
        状态=自身.上下文.sessionProjections.状态(会话,'execHostPolicy')
        目录表={} if 状态 is None else 状态['cwds']
        if 主机标识 in 目录表:
            return 目录表[主机标识]
        for 项 in 自身.允许(会话):
            if 项.种类=='exec-host' and 项.标识==主机标识:
                return 项.目录
        return None
