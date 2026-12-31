'''一次设备登出里各签发方的编排。

同一台设备同时只跑一次登出。签发方在请求进行中报上新的凭据归属时补进本次请求，
这样不必等下一次请求；补进来的那一份本次不算确认，结果里记成失败。
目录在全部签发方给出结论之前一直留着那一行。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from .异常 import 设备中心错误
lazy from .类型 import 登出结果,登出签发结果,登出失败报告
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .类型 import 登出提供方

__all__=['设备登出','详情工具','不可传']

不可传=sentinel('不可传')#递归里表示这份值不能原样传出去


class 登记项:
    '一个签发方登记'
    __slots__=('名称','提供方')

    def __init__(自身,名称:str,提供方:登出提供方):
        '记下名称与提供方'
        自身.名称=名称
        自身.提供方=提供方


class 认领:
    '一个签发方在本次请求里的位置。状态是 owned、unsupported、failed 之一'
    __slots__=('登记','状态')

    def __init__(自身,登记:登记项,状态:str):
        '记下登记与状态'
        自身.登记=登记
        自身.状态=状态


class 活动请求:
    '一次还在跑的登出。改动表收集请求期间报上来的凭据归属'
    __slots__=('改动表',)

    def __init__(自身):
        '空改动表'
        自身.改动表={}


class 设备登出:
    '跨签发方的设备登出。目录在全部签发方给出结论前一直留着那一行'
    def __init__(自身,上下文:上下文,目标:可调用):
        '目标是目录侧的「登出完成」动作。它返回 None 表示这台设备不在目录里'
        自身.上下文=上下文
        自身.目标=目标
        自身.签发方表={}
        自身.进行中={}
        自身._锁=threading.RLock()

    def 登记(自身,签发方:str,提供方:登出提供方)->可调用:
        '登记一个签发方。重名当场拒绝'
        with 自身._锁:
            if 签发方 in 自身.签发方表:
                raise 设备中心错误(f'设备登出签发方「{签发方}」已经登记','DEVICE_HUB_DUPLICATE')
            条目=登记项(签发方,提供方)
            自身.签发方表[签发方]=条目

        def 拆除():
            '卸下这一条登记'
            with 自身._锁:
                if 签发方 in 自身.签发方表 and 自身.签发方表[签发方] is 条目:
                    自身.签发方表.pop(签发方,None)
        return 拆除

    def 凭据变了(自身,签发方:str,设备标识:str):
        '签发方在请求进行中报上新的凭据归属时补进本次请求'
        with 自身._锁:
            条目=自身.签发方表[签发方] if 签发方 in 自身.签发方表 else None
            请求=自身.进行中[设备标识] if 设备标识 in 自身.进行中 else None
            if 条目 is None or 请求 is None:
                return
            请求.改动表[签发方]=条目

    def 关闭(自身):
        '所有者卸载后不再接受新的登出。已经在跑的那一次自己跑完'
        with 自身._锁:
            自身.签发方表.clear()

    def 请求(自身,设备标识:str)->登出结果:
        '向当前全部签发方发起一次登出。同一台设备同时只跑一次'
        with 自身._锁:
            if 设备标识 in 自身.进行中:
                return 登出结果('rejected',原因='in-progress')
            请求=活动请求()
            自身.进行中[设备标识]=请求
            登记表=list(自身.签发方表.values())
        try:
            return 自身._派发(设备标识,登记表,请求.改动表)
        finally:
            with 自身._锁:
                自身.进行中.pop(设备标识,None)

    def _派发(自身,设备标识:str,登记表:list,改动表:dict)->登出结果:
        '逐个问签发方是否认识这台设备，再逐个让它吊销'
        认领表=[]
        for 条目 in 登记表:
            结果=自身._核对(设备标识,条目)
            if 结果 is not None:
                认领表.append(结果)
        标记登出=自身.目标(设备标识)
        if len(认领表)==0:
            原因='no-known-issuer' if 标记登出 is not None else 'not-found'
            return 登出结果('rejected',原因=原因)
        全是谢绝=True
        for 一项 in 认领表:
            if 一项.状态!='unsupported':
                全是谢绝=False
                break
        if 全是谢绝 is True:
            return 登出结果('rejected',原因='unsupported')
        签发结果列表=[]
        for 一项 in 认领表:
            签发结果列表.append(自身._吊销(设备标识,一项))
        #请求期间才报上来的凭据：已经在这一轮里算过的跳过，其余记成失败或谢绝
        已有名=set()
        for 一行 in 签发结果列表:
            已有名.add(一行.签发方)
        for 名称,条目 in list(改动表.items()):
            if 名称 in 已有名:
                continue
            归类=自身._归类(条目)
            状态='unsupported' if 归类.状态=='unsupported' else 'failed'
            签发结果列表.append(登出签发结果(名称,状态))
        for 一行 in 签发结果列表:
            if 一行.状态!='revoked':
                return 登出结果('failed',设备标识,签发结果=tuple(签发结果列表))
        if 标记登出 is not None:
            标记登出()
        return 登出结果('completed',设备标识,签发结果=tuple(签发结果列表))

    def _归类(自身,条目:登记项)->认领:
        '按提供方的模式判断这一条是能吊销还是谢绝'
        with 自身._锁:
            仍在=条目.名称 in 自身.签发方表 and 自身.签发方表[条目.名称] is 条目
        if not 仍在:
            return 认领(条目,'failed')
        if 条目.提供方.模式=='none':
            return 认领(条目,'unsupported')
        return 认领(条目,'owned')

    def _核对(自身,设备标识:str,条目:登记项)->认领|None:
        '问一次拥有设备。抛错记一条失败报告；不认识时返回 None'
        if 条目.提供方.模式=='none':
            return 自身._归类(条目)
        try:
            认识=条目.提供方.拥有设备(设备标识)
        except Exception as 错误:
            自身._报告(条目,设备标识,'DEVICE_HUB_OWNERSHIP_FAILED',错误)
            return 认领(条目,'failed')
        if 认识 is not True:
            return None
        return 自身._归类(条目)

    def _吊销(自身,设备标识:str,一项:认领)->登出签发结果:
        '让一个签发方吊销它的凭据。抛错或详情不可传都算这一家失败'
        名称=一项.登记.名称
        if 一项.状态!='owned':
            return 登出签发结果(名称,一项.状态)
        with 自身._锁:
            仍在=名称 in 自身.签发方表 and 自身.签发方表[名称] is 一项.登记
        if not 仍在:
            return 登出签发结果(名称,'failed')
        try:
            结局=一项.登记.提供方.吊销设备(设备标识)
        except Exception as 错误:
            自身._报告(一项.登记,设备标识,'DEVICE_HUB_REVOKE_FAILED',错误)
            return 登出签发结果(名称,'failed')
        详情=结局.详情
        状态=结局.状态
        if 详情 is None:
            return 登出签发结果(名称,状态)
        快照=详情工具.公开详情检查(详情)
        if 快照 is 不可传:
            自身._报告(
                一项.登记,设备标识,'DEVICE_HUB_INVALID_REVOKE_DETAILS',
                设备中心错误('登出详情必须是无损 JSON，且不能含 __proto__ 键','DEVICE_HUB_INVALID_REVOKE_DETAILS'),
            )
            return 登出签发结果(名称,'failed')
        return 登出签发结果(名称,状态,快照)

    def _报告(自身,条目:登记项,设备标识:str,错误码:str,原因:object):
        '把失败私下交给这一家签发方。登记已经卸掉时不再打扰它'
        with 自身._锁:
            仍在=条目.名称 in 自身.签发方表 and 自身.签发方表[条目.名称] is 条目
        if not 仍在:
            return
        try:
            条目.提供方.登出失败(登出失败报告(设备标识,条目.名称,错误码),原因)
        except Exception as 错误:
            自身.上下文.日志.警告('设备登出的失败报告没能送达',错误)


class 详情工具:
    '公开详情与属性值能否原样传出'
    @staticmethod
    def 公开详情检查(详情:object)->object:
        '公开详情必须是普通 JSON 对象。不能原样传出去时返回 不可传'
        if 详情 is None or isinstance(详情,(bool,int,float,str)):
            return 详情
        if isinstance(详情,list):
            结果=[]
            for 一项 in 详情:
                检查=详情工具.公开详情检查(一项)
                if 检查 is 不可传:
                    return 不可传
                结果.append(检查)
            return 结果
        if isinstance(详情,dict):
            结果={}
            for 键名,一项 in 详情.items():
                #__proto__ 在远端解码时会被当成原型键，传出去就丢了这一项
                if not isinstance(键名,str) or 键名=='__proto__':
                    return 不可传
                检查=详情工具.公开详情检查(一项)
                if 检查 is 不可传:
                    return 不可传
                结果[键名]=检查
            return 结果
        return 不可传
