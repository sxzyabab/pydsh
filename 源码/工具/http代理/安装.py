from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import os
lazy from urllib.parse import urlparse as 解析网址
lazy from .策略 import (
    策略环境名,
    代理环境名,
    代理策略工具,
)
__all__=[
    '策略调度标记','按网址获取代理路由','子进程代理环境',
    '从环境安装代理','清空代理环境',
]

#未安装前没有活动策略。继承下来的是用户自己的代理环境。路由要交回已经在路由的那个调度标记
活动策略=None
继承代理环境=None
当前调度标记=None

class 策略调度标记:
    """已安装策略的进程级路由句柄。

    Python 无 undici Agent / Pool / ProxyAgent；本对象只证明策略已安装并可查询路由，
    关闭时仅作拆除标记（无真实连接池可关，已派发请求语义上仍可完成）
    """
    def __init__(自身,策略:dict):
        '记下按之路由的策略'
        自身.策略=策略
        自身._已关闭=False

    def 关闭(自身):
        '标记关闭；无真实连接池'
        自身._已关闭=True

直连路由={'经代理':False}

class 代理安装工具:
    '进程内代理策略的环境快照、写入、安装与子进程覆盖'

    @staticmethod
    def 快照代理环境()->dict:
        '读取本包发布的每个代理名，以 os.environ 当前所持为准'
        快照={}
        for 名称列表 in 策略环境名.values():
            for 名称 in 名称列表:
                快照[名称]=os.environ.get(名称)
        return 快照

    @staticmethod
    def 写入代理环境(各值:dict)->可调用:
        """把每个代理名设为各值所持值，值为 None 的名则删除。
        返回把每个名恢复到本调用前状态的函数"""
        #写任何一个之前快照每个名。Windows 大小写不敏感折叠环境名，因此写小写后再读大写会读回刚写的值。
        先前=代理安装工具.快照代理环境()
        for 名称 in 先前:
            目标值=各值.get(名称)
            if 目标值 is None:
                os.environ.pop(名称,None)
            else:
                os.environ[名称]=目标值
        def 恢复():
            '把每个名恢复到写入前状态'
            for 名称,先前值 in 先前.items():
                if 先前值 is None:
                    os.environ.pop(名称,None)
                else:
                    os.environ[名称]=先前值
        return 恢复

def 按网址获取代理路由(网址:object)->dict:
    """决定如何发送一次请求，并交回该决定假定的传输标记。

    网址为 urllib.parse 解析结果。未安装则直连；经代理臂携带已按本策略路由的调度标记
    """
    策略=活动策略
    调度器=当前调度标记
    if 策略 is None or 调度器 is None:
        return 直连路由
    代理=代理策略工具.按网址获取代理(策略,网址)
    if 代理 is None:
        return 直连路由
    return {'经代理':True,'代理':代理,'调度器':调度器}

def 从环境安装代理(环境:object,报告:可调用)->可调用:
    """从环境解析本进程代理策略并安装。

    解析、报告与安装是一次操作。环境提供但本包不能用的值报告并跳过而非抛出。
    返回恢复先前策略与环境的拆除器
    """
    结果=代理策略工具.解析代理策略(环境)
    for 诊断 in 结果.诊断:
        报告(诊断.消息)
    策略=结果.策略
    global 活动策略,当前调度标记,继承代理环境
    先前策略=活动策略
    if 策略['来源']=='none':
        #叠在已安装策略上的直连策略必须真正停止代理。只记录策略会留下先前标记——且 mode off 会成静默空操作。
        if 先前策略 is None:
            活动策略=策略
            def 拆除空():
                '恢复空策略'
                global 活动策略
                活动策略=先前策略
            return 拆除空
        先前已装=当前调度标记
        #下层安装把规范化策略发布进环境；无活动策略则恢复用户自己的值。
        恢复环境=代理安装工具.写入代理环境(继承代理环境) if 继承代理环境 is not None else None
        #Node 侧此处 setGlobalDispatcher(new Agent())；Python 无对等全局 dispatcher，仅清安装标记。
        活动策略=策略
        当前调度标记=None
        def 拆除直连覆盖():
            '恢复先前策略、标记与环境'
            global 活动策略,当前调度标记
            活动策略=先前策略
            当前调度标记=先前已装
            if 恢复环境 is not None:
                恢复环境()
        return 拆除直连覆盖
    先前继承=继承代理环境
    if 先前继承 is None:
        继承代理环境=代理安装工具.快照代理环境()
    待发布={}
    for 字段,名称列表 in 策略环境名.items():
        字段值=策略.get(字段) if 字段!='绕过代理' else 策略['绕过代理']
        for 名称 in 名称列表:
            待发布[名称]=字段值
    恢复写入=代理安装工具.写入代理环境(待发布)
    def 恢复环境():
        '恢复环境与继承指针'
        global 继承代理环境
        恢复写入()
        继承代理环境=先前继承
    先前已装=当前调度标记
    标记=策略调度标记(策略)
    活动策略=策略
    当前调度标记=标记
    def 拆除代理():
        '恢复先前全局状态并关闭调度标记'
        global 活动策略,当前调度标记
        活动策略=先前策略
        当前调度标记=先前已装
        恢复环境()
        标记.关闭()
    return 拆除代理

def 子进程代理环境()->dict:
    """派生子进程需要的代理环境。

    子进程继承父环境，而本进程已重写为自身已解析策略。用户导出的代理名恢复为其所写；
    未命名方案携带已解析值。旁路列表始终是已解析的。含本包拒绝过的值时扣下 NODE_USE_ENV_PROXY
    """
    策略=活动策略
    继承=继承代理环境
    if 策略 is None or 策略['来源']=='none' or 继承 is None:
        return {}
    覆盖={'NODE_USE_ENV_PROXY':'1'}#环境变量名保留英文
    for 字段,名称列表 in 策略环境名.items():
        解析后的值=策略.get(字段) if 字段!='绕过代理' else 策略['绕过代理']
        #任一大小写命名方案即认领该方案：子得到用户所写、所写大小写。
        已命名=字段!='绕过代理' and any(继承.get(名称) is not None for 名称 in 名称列表)
        for 名称 in 名称列表:
            覆盖[名称]=继承.get(名称) if 已命名 else 解析后的值
    节点解析名=策略环境名['http代理']+策略环境名['https代理']
    含不受支持=False
    for 名称 in 节点解析名:
        if 覆盖.get(名称) is None:
            continue
        解析结果=解析网址(覆盖[名称])
        协议=(解析结果.scheme+':') if 解析结果.scheme else ''
        if 协议 not in frozenset(['http:','https:']):
            含不受支持=True
            break
    if 含不受支持:
        覆盖.pop('NODE_USE_ENV_PROXY',None)
    return 覆盖

def 清空代理环境()->dict:
    """从派生子进程移除每个代理名的环境覆盖。
    None 表示删除继承名"""
    return {名称:None for 名称 in 代理环境名}
