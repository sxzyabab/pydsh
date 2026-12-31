'宿主流、操作提示，以及标签页是否可见'
from __future__ import annotations
lazy import threading
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
if 仅类型检查:
    from ....依赖.cordis import 上下文
__all__=['创建流来源','创建面板来源','折叠状态','创建提示来源','创建可见来源']
面板变了='forge-panel/panel-changed'#任一会话面板流发布时广播，载荷带会话标识
提示变了='forge-panel/notice-changed'#提示来源发布时广播
可见变了='forge-panel/visibility-changed'#任一会话可见性变化时广播，载荷带会话标识
变更状态变了='forge-panel/change-states-changed'#会话列表共用状态流发布时广播


def 读取帧值(数据帧:object)->object:
    '网关帧取出 value 并确认。普通值原样返回'
    if hasattr(数据帧,'value') and hasattr(数据帧,'accept'):
        帧内容=数据帧.value
        数据帧.accept()
        return 帧内容
    return 数据帧


class 流来源:
    '一份会话流快照。建好就打开，关闭后停；每次发布用事实名广播'
    def __init__(自身,依赖:dict,初值:object,折叠:可调用,上下文:上下文,事件名:str,会话标识:str|None=None):
        '记下打开方式与折叠规则，并立刻打开流'
        自身.依赖=依赖
        自身.折叠=折叠
        自身.上下文=上下文
        自身.事件名=事件名
        自身.会话标识=会话标识#载荷里的归属。事实名对全部会话是同一个
        自身.快照={'state':初值,'disconnected':False}
        自身.运行=None
        自身.开始()

    def 发布(自身,下一:dict):
        '换上快照并广播。载荷只带归属，订阅方醒来自己读自己那一份'
        自身.快照=下一
        自身.上下文.广播(自身.事件名,自身.会话标识)

    def 停止(自身):
        '中止当前流'
        运行=自身.运行
        自身.运行=None
        if 运行 is None:
            return
        运行['信号'].set()
        数据流=运行['流']
        if hasattr(数据流,'dispose'):
            数据流.dispose()
        elif hasattr(数据流,'close'):
            数据流.close()

    def 开始(自身):
        '打开流并在线程里折叠每一帧'
        控制器=threading.Event()
        数据流=自身.依赖['open'](控制器)
        打开={'控制器':控制器,'信号':控制器,'流':数据流}
        自身.运行=打开
        if 自身.快照['disconnected']:
            下一=dict(自身.快照)
            下一['disconnected']=False
            自身.发布(下一)

        def 读取流帧():
            '读到结束或失败就标成断开'
            try:
                for 数据帧 in 数据流:
                    if 自身.运行 is not 打开:
                        return
                    自身.发布({'state':自身.折叠(自身.快照['state'],读取帧值(数据帧)),'disconnected':False})
            except BaseException:
                pass
            if 自身.运行 is not 打开:
                return
            自身.运行=None
            下一=dict(自身.快照)
            下一['disconnected']=True
            自身.发布(下一)

        threading.Thread(target=读取流帧, daemon=True).start()

    def 重置(自身):
        '流结束之后重新打开'
        自身.停止()
        自身.重连()

    def 重连(自身):
        '流结束之后再打开。还在跑则不动'
        if 自身.运行 is not None:
            return
        自身.开始()

    def 关闭(自身):
        '停止流'
        自身.停止()

    def 读快照(自身)->dict:
        '当前流快照'
        return 自身.快照


def 创建流来源(依赖:dict,初值:object,折叠:可调用,上下文:上下文,事件名:str,会话标识:str|None=None)->流来源:
    '建一份会广播的流来源'
    return 流来源(依赖,初值,折叠,上下文,事件名,会话标识)


def 创建面板来源(依赖:dict,上下文:上下文,会话标识:str)->流来源:
    '一个会话的最新面板状态。事实名对全部会话是同一个'
    return 流来源(依赖,None,lambda 先前,状态:状态,上下文,面板变了,会话标识)


def 折叠状态(状态:dict,数据帧:dict)->dict:
    'baseline 换掉全部。changed 盖住它带的网址'
    if 数据帧.get('type')=='baseline':
        下一={}
    else:
        下一=dict(状态)
    for 状态项 in 数据帧.get('states') or []:
        下一[状态项['url']]=状态项
    return 下一


class 提示来源:
    '操作结果。序号变了就换一条提示'
    def __init__(自身,上下文:上下文):
        '状态长在字段上'
        自身.上下文=上下文
        自身.提示=None
        自身.序号=0

    def 读快照(自身)->dict|None:
        '当前提示，没有就是 None'
        return 自身.提示

    def 发布(自身,下一:dict|None):
        '换上提示并广播'
        自身.提示=下一
        自身.上下文.广播(提示变了)

    def 报告(自身,文案键:str,选项:dict|None=None):
        '显示一条提示，换掉正在显示的'
        if 选项 is None:
            选项={}
        自身.序号=自身.序号+1
        自身.发布({
            'key':文案键,
            'params':选项.get('params') or {},
            'tone':选项.get('tone') or 'failure',
            'undo':选项.get('undo'),
            'seq':自身.序号,
        })

    def 关闭(自身):
        '清掉当前提示'
        自身.发布(None)


def 创建提示来源(上下文:上下文)->提示来源:
    '建一份会广播的操作提示'
    return 提示来源(上下文)


class 可见来源:
    '这个会话的变更请求标签页是否可见'
    def __init__(自身,上下文:上下文,会话标识:str):
        '初始不可见'
        自身.上下文=上下文
        自身.会话标识=会话标识#载荷里的归属。事实名对全部会话是同一个
        自身.可见=False

    def 读快照(自身)->bool:
        '当前可见性'
        return 自身.可见

    def 设(自身,下一:bool):
        '没变就不通知'
        if 下一==自身.可见:
            return
        自身.可见=下一
        自身.上下文.广播(可见变了,自身.会话标识)


def 创建可见来源(上下文:上下文,会话标识:str)->可见来源:
    '建一份会广播的可见性来源'
    return 可见来源(上下文,会话标识)
