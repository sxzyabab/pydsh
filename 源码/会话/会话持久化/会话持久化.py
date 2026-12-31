'经每会话标识寻址的耐久仅追加会话存储。已存会话是已经落盘的日志；写打开独占那一次追加'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from dataclasses import dataclass as 数据类
lazy from ...依赖.cordis import 服务
lazy from .异常 import 持久化错误
if 仅类型检查:
    from ...依赖.cordis import 上下文


@数据类(frozen=True)
class 会话快照:
    '一条列出或观察结果。带不带某个键是线协议事实：格式状态与字节大小可能缺席，也可能显式为 null，两者在交出去时不等价'
    会话头:dict
    修订:object
    格式状态:object=None
    字节大小:object=None
    带格式状态:bool=False
    带字节大小:bool=False

    def 转字典(自身)->dict:
        '交给别的包时按原键组回；没带上的键不写'
        if 自身.带字节大小:
            return {
                'header':自身.会话头,'formatStatus':自身.格式状态,
                'revision':自身.修订,'sizeBytes':自身.字节大小,
            }
        if 自身.带格式状态:
            return {'header':自身.会话头,'formatStatus':自身.格式状态,'revision':自身.修订}
        return {'header':自身.会话头,'revision':自身.修订}


__all__=['会话持久化']


class 会话持久化(服务):
    '经每会话句柄寻址的耐久仅追加会话存储'
    def __init__(自身,上下文:上下文):
        '以 sessionPersistence 名安装服务；抽象类不可直接实例化'
        if type(自身) is 会话持久化:#直接实例化抽象类
            raise 持久化错误('@deepseek-ai/dsh-session-persistence 是抽象持久化服务；请改加载后端实现')
        自身.identity=object()#进程内实例身份，代理共享、替换后不同
        super().__init__(上下文,'sessionPersistence')

    def 创建(自身,会话头:dict,选项:dict|None=None)->object:
        '创建新的已存会话并取得其写所有权'
        raise NotImplementedError('创建')

    def 打开(自身,标识:str,访问:str,选项:dict|None=None)->object:
        '打开已有已存会话；`write` 原子声明单写者所有权'
        raise NotImplementedError('打开')

    def 观察(自身,标识:str,选项:dict|None=None)->dict|None:
        '在不读事件日志、不取所有权的情况下观察一个已存会话'
        raise NotImplementedError('观察')

    def 列出(自身,选项:dict|None=None)->list:
        '列举本进程可见的每个已存会话，无承诺顺序'
        raise NotImplementedError('列出')

    def 定位(自身,会话头:dict)->dict:
        '解析此后端为一个会话的独立本地产物'
        raise NotImplementedError('定位')

    def 检查(自身,标识:str,信号:object=None)->dict:
        '检查不可变逻辑会话，不提交恢复也不发布它'
        raise NotImplementedError('检查')

    def 列出快照(自身,信号:object=None)->list:
        '列出已物化会话及其廉价的每日志变更令牌'
        raise NotImplementedError('列出快照')

    def 能力(自身)->dict:
        '报告本后端支持的可选操作。键为 delete，表示能否预留并删除已存会话'
        raise NotImplementedError('能力')

    def 预留删除(自身,标识:str,选项:dict|None=None)->object:
        '''取并持有该会话的跨进程写锁用于删除，不等待。

        会话不存在时仍交出预留，只持有本进程的写声明。调用方必须删除或释放它。'''
        raise NotImplementedError('预留删除')
