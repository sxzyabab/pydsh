'页面上的已安装应用、上次选择，以及打开工作区目录的请求。'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import json
lazy from dataclasses import dataclass as 数据类,field as 字段
lazy from ...宿主.在应用中打开 import 应用列表路由,打开路由
lazy from .应用列表 import 应用标签键
lazy from .异常 import 在应用中打开错误
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['操作状态','在应用中打开状态','在应用中打开存储','在应用中打开控制器','应用变了']

应用变了='open-in-app/changed'#应用表、选择与打开阶段变化，在应用中打开存储广播


@数据类
class 操作状态:
    '一次打开的宿主阶段与路径'
    阶段:str='idle'
    路径:object=None


@数据类
class 在应用中打开状态:
    '已安装应用、上次选择与打开阶段'
    应用列:object=None
    选择:str=''
    操作:操作状态=字段(default_factory=操作状态)


class 在应用中打开存储:
    '这一页应用表、选择与打开请求的唯一所有者。变化用 context 广播'
    事件名=应用变了

    def __init__(自身,上下文:上下文):
        '状态就长在存储上'
        自身.上下文=上下文
        自身.状态=在应用中打开状态()

    def 读快照(自身)->在应用中打开状态:
        '当前状态。两次变化之间是同一个对象'
        return 自身.状态


class 在应用中打开控制器:
    '''每页读一次已安装应用，记住选择，并把打开请求交给主机。

    取数 是唯一的宿主通道，签名 (路由, 选项) -> dict：
        成功 {'ok': True, '载荷': dict}
        失败 {'ok': False, 'status': int}
    缺省通道恒抛错，所以应用表停在空列表，按钮不出现。
    应用表快照是 list，空表示没有可命名的应用。
    选择快照是 str，空串表示还没选过。
    操作快照是 操作状态，阶段为 idle、busy 或 error。'''
    def __init__(自身,上下文:上下文,取数:可调用|None=None):
        '缺省通道恒抛错：这个网页引擎不通过浏览器请求宿主'
        自身.上下文=上下文
        自身.存储=在应用中打开存储(上下文)
        if 取数 is None:
            def 拒绝(路由:object,选项:object)->dict:
                '没有取数通道'
                raise RuntimeError('这个网页引擎不再通过浏览器请求宿主 '+str(路由))

            自身.取数=拒绝
        else:
            自身.取数=取数
        自身.加载中=None

    def 读应用表(自身)->object:
        '已安装应用标识列'
        return 自身.存储.读快照().应用列

    def 读选择(自身)->str:
        '上次选中的应用标识'
        return 自身.存储.读快照().选择

    def 读操作(自身)->操作状态:
        '打开请求的阶段与路径'
        return 自身.存储.读快照().操作

    def 订(自身,监听:可调用)->可调用:
        '应用表、选择与打开阶段共用一条广播。广播不带载荷，这里折成无参回调'
        def 变化(*_忽略:object):
            监听()
        return 自身.上下文.监听(自身.存储.事件名,变化)

    def 当前应用(自身)->str|None:
        '记住的、并且还能命名的应用。没有就用列表第一项'
        态=自身.存储.读快照()
        表=态.应用列
        可用=[]
        if 表 is not None:
            for 标识 in 表:
                if 标识 in 应用标签键:
                    可用.append(标识)
        选择=态.选择
        if 选择 in 可用:
            return 选择
        if len(可用)==0:
            return None
        return 可用[0]

    def 加载(自身):
        '每个控制器只读一次。失败发布空列表，按钮不出现'
        if 自身.加载中 is not None:
            return
        自身.加载中=True
        自身.跑()

    def 选定(自身,应用标识:str):
        '记住这次选的应用。正在打开时不改'
        态=自身.存储.读快照()
        if 态.操作.阶段!='busy':
            态.选择=应用标识
            自身.上下文.广播(自身.存储.事件名)

    def 启动(自身,应用标识:object,路径:object):
        '用这个应用打开工作区目录。进行中的请求忽略。失败时阶段写成 error 再抛出'
        态=自身.存储.读快照()
        if 态.操作.阶段=='busy':
            return
        态.操作=操作状态(阶段='busy',路径=路径)
        自身.上下文.广播(自身.存储.事件名)
        正文={'app':应用标识,'path':路径}
        try:
            响应=自身.取数(打开路由,{
                'method':'POST',
                'headers':{'content-type':'application/json'},
                'body':json.dumps(正文,ensure_ascii=False,separators=(',',':')),
            })
            if 响应['ok'] is not True:
                状态=响应['status'] if 'status' in 响应 else None
                raise 在应用中打开错误('打开失败：HTTP '+str(状态))
        except Exception:
            态.操作=操作状态(阶段='error',路径=路径)
            自身.上下文.广播(自身.存储.事件名)
            raise
        态.操作=操作状态(阶段='idle',路径=路径)
        自身.上下文.广播(自身.存储.事件名)

    def 跑(自身):
        '读已安装应用。通道失败就当成没有应用'
        应用=[]
        try:
            响应=自身.取数(应用列表路由,{
                'headers':{'accept':'application/json'},
            })
            if 响应['ok'] is True and '载荷' in 响应:
                载荷=响应['载荷']
                if type(载荷) is dict and 'apps' in 载荷:
                    表=载荷['apps']
                    if type(表) in (list,tuple):
                        for 标识 in 表:
                            if type(标识) is str:
                                应用.append(标识)
        except Exception:
            应用=[]
        态=自身.存储.读快照()
        态.应用列=应用
        自身.上下文.广播(自身.存储.事件名)
