'''本机与浏览器的设备身份目录，以及它们的在线状态。

目录按设备标识存行，一次已认证连接在目录里占一条绑定。认证提供方登记连接，
识别来源负责把同一个人在不同连接上的登录归到同一台设备，登出签发方负责吊销凭据。
界面直接读这个服务，不经过线路协议，也不为浏览器另建一棵树。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from uuid import uuid4 as 生成标识
lazy from ...依赖.cordis import 服务
lazy from .异常 import 设备目录不可用错误,设备身份非法错误,设备中心错误,设备重复登记错误
lazy from .识别 import 浏览器配置来源,识别工具
lazy from .浏览器详情 import 详情合并工具
lazy from .观察 import 设备观察台
lazy from .登出 import 设备登出,详情工具,不可传
lazy from .行 import 已登出,绑定,行工具,设备行
lazy from .设备配置 import 主机标识变量,设备中心配置,识别策略
lazy from .设备登记面 import 设备登记面
lazy from .设备属性面 import 设备属性面,属性工具
lazy from .设备在线面 import 设备在线面
lazy from .类型 import (
    设备身份,设备加入事件,设备绑定事件,设备解绑事件,设备识别事件,设备移除事件,
    设备登录,设备目录行,
)
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['设备目录变了','设备中心']

设备目录变了='device-hub/changed'#目录内容变了，界面按这条事实重读


class 设备中心(设备登记面,设备属性面,设备在线面,服务):
    '设备目录：登记身份、认领同一台设备、发布在线状态、按签发方登出'
    依赖=[]
    Config=设备中心配置

    def __init__(自身,上下文:上下文,配置值:设备中心配置):
        '建空目录，并挂上内建的浏览器配置识别'
        super().__init__(上下文,'deviceHub')
        自身.配置=配置值
        自身.主机标识=主机标识变量.get()
        if 自身.主机标识 is None:
            #本仓单树没有连接服务，主机标识按目录实例生成：目录重载沿用，进程重启才换
            自身.主机标识=生成标识()
        自身.行表={}
        自身.属性主表={}
        自身.对等表={}
        自身.识别=None
        自身.识别代次=0
        自身._条件=threading.Condition()
        自身.已关闭=False
        自身.观察台=设备观察台(上下文)
        自身.登出=设备登出(上下文,自身._登出目标)
        if 自身.配置.认浏览器配置 is True:
            自身._挂识别(识别策略(浏览器配置来源,自身._核验浏览器配置))

        def 安装寿命()->可调用:
            '目录卸载时停掉全部观察与在线流'
            def 拆除():
                '先把目录标成关闭，再逐个放掉行。关闭失败向上抛'
                自身.已关闭=True
                with 自身._条件:
                    自身.识别=None
                    自身.识别代次+=1
                    自身._条件.notify_all()
                自身.观察台.关闭()
                for 目录行 in list(自身.行表.values()):
                    自身._释放行(目录行)
                自身.行表.clear()
                自身.对等表.clear()
                自身.登出.关闭()
            return 拆除
        上下文.副作用(安装寿命,'device-hub: directory lifetime')

    def _登记(自身,对等:object,登录:设备登录,来源:str)->object:
        '建一条绑定并挂上目录'
        自身._断言可用()
        if 对等.已取消 is True:
            raise 设备目录不可用错误('这条连接已经取消','device-hub/unbound')
        if 对等 in 自身.对等表:
            raise 设备重复登记错误('这条连接已经绑定了设备','DEVICE_HUB_DUPLICATE')
        登录毫秒=登录.登录毫秒
        if 登录毫秒 is not None:
            if isinstance(登录毫秒,bool) or not isinstance(登录毫秒,int) or 登录毫秒<0:
                raise 设备身份非法错误(
                    '设备登录时刻必须是非负的 Unix 毫秒','DEVICE_HUB_INVALID_LOGIN_TIME')
        身份=登录.身份
        先前=自身.行表[身份.标识] if 身份.标识 in 自身.行表 else None
        目录行=先前 if 先前 is not None else 行工具.新行(身份)
        绑定项=绑定(目录行,身份,来源)
        绑定项.上次设备标识=登录.上次设备标识
        绑定项.登录毫秒=登录毫秒

        def 安装()->可调用:
            '把绑定挂进行、挂进连接表'
            自身._挂上(绑定项,目录行,身份)
            自身.对等表[对等]=绑定项
            return 自身._摘下绑定(绑定项,对等)
        停止=自身.上下文.副作用(安装,'device-hub: verified Peer')
        绑定项.停止=停止
        事件=[]
        if 自身.观察台.有生命周期观察:
            if 先前 is None:
                事件.append(设备加入事件('added',行工具.行投影(目录行)))
            事件.append(设备绑定事件('bound',身份.标识,对等.标识))
        自身._发布变更(事件,身份.标识)
        return 停止

    def _挂上(自身,绑定项:绑定,目录行:设备行,身份:设备身份):
        '把这一份身份并进这一行，并收下它在目录里的位置'
        目录行.身份=目录行.身份.合并(身份)
        if 绑定项.来源=='provider':
            目录行.离身详情=None
        登录毫秒=绑定项.登录毫秒
        if 登录毫秒 is not None and (目录行.最近登录毫秒 is None or 登录毫秒>目录行.最近登录毫秒):
            目录行.最近登录毫秒=登录毫秒
        #每次绑定换一个新代次，旧的登出标记不会盖住后来的登录
        目录行.登录代次=object()
        if 目录行.占位 is True:
            目录行.占位=绑定项.来源=='login' and 绑定项.识别来源 is None
        目录行.绑定集.add(绑定项)
        绑定项.行=目录行
        自身.行表[身份.标识]=目录行
        for 撤走 in list(目录行.待批):
            撤走()

    def _摘下绑定(自身,绑定项:绑定,对等:object)->可调用:
        '解绑：摘连接，必要时删行或裁掉最久没连的行'
        当前=绑定项.行
        设备标识=当前.身份.标识
        当前.绑定集.discard(绑定项)
        自身.对等表.pop(对等,None)
        事件=[设备解绑事件('unbound',设备标识,对等.标识)]
        if len(当前.绑定集)==0:
            if 绑定项.页面详情 is not None:
                当前.离身详情=详情合并工具.合并详情(绑定项.页面详情,当前.离身详情)
            #占位行在最后一个登录离开时退场；登录已认到别的设备时这一格也退场
            if 当前.占位 is True and (当前.已连接 is not True or 自身._有先前可列(绑定项) is True):
                自身.行表.pop(设备标识,None)
                事件.append(设备移除事件('removed',设备标识))
            else:
                自身._裁空行(事件)
        自身._发布变更(事件,设备标识)
        绑定项.已结束=True
        with 自身._条件:
            自身._条件.notify_all()

    def _裁空行(自身,事件:list):
        '空行超过上限时从最旧的开始删'
        空行=自身._空行()
        超出=len(空行)-自身.配置.最大设备数
        if 超出<=0:
            return
        for 目录行 in 空行[:超出]:
            自身.行表.pop(目录行.身份.标识,None)
            自身._释放行(目录行)
            事件.append(设备移除事件('removed',目录行.身份.标识))

    def _认领(自身,对等:object,绑定项:绑定,来源:str,键:object):
        '把一条登录归到来源推出的设备上'
        if 绑定项.来源=='provider':
            return None
        if not isinstance(键,str) or 键=='':
            raise 设备身份非法错误(
                '设备识别需要一个非空的键','DEVICE_HUB_INVALID_RECOGNITION')
        标识=识别工具.识别设备标识(来源,键)
        先前=绑定项.行
        if 绑定项.识别来源 is not None and 先前.身份.标识!=标识:
            raise 设备中心错误(
                '这条登录已经认到了另一台设备','device-hub/recognition-conflict')
        绑定项.识别来源=来源
        if 先前.身份.标识==标识:
            先前.占位=False
            自身._发布设备(标识)
            return None
        先前.绑定集.discard(绑定项)
        身份=设备身份(
            标识,绑定项.登记身份.种类,绑定项.登记身份.安全,
            绑定项.登记身份.型号,绑定项.登记身份.平台,绑定项.登记身份.平台版本,
            绑定项.登记身份.浏览器,
        )
        已有=自身.行表[标识] if 标识 in 自身.行表 else None
        设备=已有 if 已有 is not None else 行工具.新行(身份)
        退掉=先前.占位 is True and len(先前.绑定集)==0
        if 退掉 is True:
            自身.行表.pop(先前.身份.标识,None)
            自身._合并属性(设备,先前)
        if 绑定项.见过网关 is True:
            设备.已连接=True
        自身._挂上(绑定项,设备,身份)
        事件=[]
        if 已有 is None and 自身.观察台.有生命周期观察:
            事件.append(设备加入事件('added',行工具.行投影(设备)))
        事件.append(设备识别事件('identified',先前.身份.标识,标识,对等.标识))
        if 退掉 is True:
            事件.append(设备移除事件('removed',先前.身份.标识))
        自身._裁空行(事件)
        自身._发布变更(事件,先前.身份.标识,标识)
        return None

    def _合并属性(自身,设备:设备行,登录行:设备行):
        '把被并掉的登录行上的属性搬到设备上。同名键按登记的合并规则取舍'
        for 键名,登录值 in 登录行.属性表.items():
            if 键名 not in 设备.属性表:
                设备.属性表[键名]=登录值
                continue
            主=自身.属性主表[键名] if 键名 in 自身.属性主表 else None
            合并=None if 主 is None else 主.合并
            if 合并 is None:
                continue
            try:
                结果=合并(属性工具.复制值(设备.属性表[键名]),属性工具.复制值(登录值))
            except Exception as 错误:
                自身.上下文.日志.警告(f'设备属性「{键名}」没能合并，识别设备保留原值',错误)
                continue
            检查=详情工具.公开详情检查(结果)
            if 检查 is 不可传:
                自身.上下文.日志.警告(f'设备属性「{键名}」的合并结果传不出去，识别设备保留原值')
                continue
            设备.属性表[键名]=检查

    def _清属性键(自身,键:str):
        '从每一行上摘掉这个属性键，变过的重新发布'
        变过=[]
        for 标识,目录行 in list(自身.行表.items()):
            if 键 in 目录行.属性表:
                del 目录行.属性表[键]
                变过.append(标识)
        for 标识 in 变过:
            自身._发布设备(标识)

    def _挂识别(自身,策略:识别策略|None):
        '换掉当前识别来源，并叫醒在等的在线流'
        with 自身._条件:
            自身.识别=策略
            自身.识别代次+=1
            自身._条件.notify_all()

    def _投影(自身,标识:str)->设备目录行|None:
        '读一台设备的投影，不看目录是否已关闭'
        目录行=自身.行表[标识] if 标识 in 自身.行表 else None
        if 目录行 is None:
            return None
        return 行工具.行投影(目录行)

    def _发布设备(自身,标识:str):
        '发布一台设备的最新投影，变了就让界面知道'

        def 读投影()->设备目录行|None:
            '读这一台设备当前的投影'
            return 自身._投影(标识)
        变过=自身.观察台.发布设备(标识,读投影)
        if 变过 is True:
            自身.上下文.广播(设备目录变了)

    def _发布变更(自身,事件表:list,*标识:object):
        '发布一批成员变更，并顺带发布涉及的行。行内容变了就广播一次'
        待查=list(标识)
        for 事件 in 事件表:
            if 事件.种类=='removed':
                待查.append(事件.设备标识)
        见过=set()
        唯一=[]
        for 一项 in 待查:
            if 一项 in 见过:
                continue
            见过.add(一项)
            唯一.append(一项)

        def 发布():
            '先发成员变更，再发每一行的内容'
            自身.观察台.发布(事件表)
            for 一项 in 唯一:
                自身._发布设备(一项)
        自身.观察台.批量(发布)


default=设备中心
