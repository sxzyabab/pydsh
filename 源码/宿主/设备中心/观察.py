'''把目录改动按提交顺序送给登记的观察者。

每个观察者只收自己该收的那一份内容。投影是冻结对象，改不动目录里的原件。
一次目录操作里的多条改动先进队列，操作结束后按队列顺序交付。
'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy from ...依赖.cordis import 纤程状态
lazy from .类型 import 设备观察移除,设备观察更新
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=['设备观察台']


class 观察记录:
    '一个观察者。纤程在它就还能收'
    __slots__=('上下文','监听','报告','拆除')

    def __init__(自身,上下文:上下文,监听:可调用,报告:可调用):
        '记下归属上下文、回调与错误上报'
        自身.上下文=上下文
        自身.监听=监听
        自身.报告=报告
        自身.拆除=None


class 设备观察台:
    '目录改动的分发台。名单只在发布时取快照，交付前再判一次还在不在'
    def __init__(自身,上下文:上下文):
        '以设备中心自己的作用域持有全部分发'
        自身.所有者=上下文
        自身.生命周期表=set()
        自身.目录表=set()
        自身.设备表={}
        自身.当前={}
        自身.待交付=[]
        自身.忙=False
        自身._锁=threading.RLock()

    @property
    def 有生命周期观察(自身)->bool:
        '有没有插件在听目录成员与绑定的变更'
        return len(自身.生命周期表)>0

    def 观察(自身,上下文:上下文,监听:可调用,快照:object)->可调用:
        '订阅目录成员与连接绑定的变更。先收一份当前快照，再按顺序收变更'
        return 自身._订阅(上下文,自身.生命周期表,监听,快照,'lifecycle')

    def 观察设备(自身,上下文:上下文,标识:str,监听:可调用,快照:object)->可调用:
        '订阅一台设备的记录。记录不在时快照里的设备为 None'
        组=自身.设备表[标识] if 标识 in 自身.设备表 else set()
        初始=快照

        def 取得组():
            '首次登记时占住这张表，并记下当前投影'
            自身.设备表[标识]=组
            if 快照.设备 is not None and 标识 not in 自身.当前:
                自身.当前[标识]=快照.设备

        def 放掉组():
            '最后一个观察者离开时删表；目录也没人看了就丢掉投影'
            if len(组)>0:
                return
            自身.设备表.pop(标识,None)
            if len(自身.目录表)==0:
                自身.当前.pop(标识,None)

        return 自身._订阅(上下文,组,监听,初始,'content',取得组,放掉组)

    def 观察目录(自身,上下文:上下文,监听:可调用,设备:object)->可调用:
        '订阅整份目录。先收当前全部行，再收逐行变更'
        初始=设备

        def 取得组():
            '首次有目录观察者时把当前行全部记下'
            if len(自身.目录表)==0:
                for 一行 in 设备.设备:
                    自身.当前[一行.标识]=一行

        def 放掉组():
            '目录没人看了，只留单台观察者自己的记录'
            if len(自身.目录表)>0:
                return
            for 标识 in list(自身.当前):
                if 标识 not in 自身.设备表:
                    自身.当前.pop(标识,None)

        return 自身._订阅(上下文,自身.目录表,监听,初始,'content',取得组,放掉组)

    def _订阅(自身,上下文:上下文,组:set,监听:可调用,初始:object,种类:str,取得组:可调用|None=None,放掉组:可调用|None=None)->可调用:
        '登记一个观察者并立刻把初始值排进队列。离开作用域时自动摘掉'
        记录=None

        def 上报(错误:object):
            '观察者自己的失败只记一条警告，不打断别的观察者'
            上下文.日志.警告('设备中心的'+('内容' if 种类=='content' else '成员')+'观察者失败',错误)

        def 登记()->可调用:
            '进入作用域时加进名单，返回摘掉的拆除器'
            nonlocal 记录
            if 取得组 is not None:
                取得组()
            记录=观察记录(上下文,监听,上报)
            组.add(记录)

            def 摘掉():
                '从名单里拿掉这一条'
                if 记录 in 组:
                    组.remove(记录)
                if 放掉组 is not None:
                    放掉组()
            return 摘掉
        拆除=上下文.副作用(登记,'device-hub: '+种类+' observer')

        def 退订():
            '重复退订是空操作'
            拆除()
        记录.拆除=退订
        自身._排队(组,[记录],[初始])
        return 退订

    def 发布设备(自身,标识:str,读取:可调用)->bool:
        '把一台设备的最新投影交给订阅者。投影没有变化就返回 False'
        下一=读取()
        原先=自身.当前[标识] if 标识 in 自身.当前 else None
        if 原先==下一:
            return False
        #当前投影始终跟着目录走，有没有人在听都一样
        if 下一 is None:
            自身.当前.pop(标识,None)
        else:
            自身.当前[标识]=下一
        if 下一 is None:
            事件=设备观察移除('removed',标识)
        else:
            事件=设备观察更新('updated',下一)
        组=自身.设备表[标识] if 标识 in 自身.设备表 else None
        if 组 is not None:
            自身._排队(组,list(组),[事件])
        if len(自身.目录表)>0:
            自身._排队(自身.目录表,list(自身.目录表),[事件])
        return True

    def 发布(自身,事件表:list):
        '把一批目录成员变更交给当前的观察者'
        if len(事件表)>0 and 自身.有生命周期观察:
            自身._排队(自身.生命周期表,list(自身.生命周期表),事件表)

    def 批量(自身,改动:可调用)->object:
        '最外层操作结束之后才交付。操作中途记下的改动排在这一批之后'
        with 自身._锁:
            if 自身.忙:
                return 改动()
            自身.忙=True
        try:
            结果=改动()
        finally:
            while True:
                with 自身._锁:
                    if len(自身.待交付)==0:
                        自身.忙=False
                        break
                    队列=list(自身.待交付)
                    自身.待交付=[]
                for 交付 in 队列:
                    交付()
        return 结果

    def 关闭(自身):
        '所有者卸载时停掉全部交付'
        with 自身._锁:
            全部=[]
            全部.extend(自身.生命周期表)
            全部.extend(自身.目录表)
            for 组 in 自身.设备表.values():
                全部.extend(组)
            自身.待交付=[]
        for 记录 in 全部:
            if 记录.拆除 is not None:
                记录.拆除()

    def _排队(自身,组:set,观察者列表:list,值列表:list):
        '把这一批值排进队列。交付时再判观察者还在不在'
        def 交付():
            '按值、按观察者的次序交付。冻结对象按引用交出'
            for 取值 in 值列表:
                for 观察者 in 观察者列表:
                    #纤程卸载期间 Cordis 可能已经开始清理，这时不再交付
                    if 观察者 not in 组:
                        continue
                    if 观察者.上下文.纤程.状态==纤程状态.卸载中:
                        continue
                    if 自身.所有者.纤程.状态==纤程状态.卸载中:
                        continue
                    自身._交付(观察者,取值)

        def 排入():
            '把这一批交付排到当前批次之后'
            自身.待交付.append(交付)
        自身.批量(排入)

    def _交付(自身,观察者:观察记录,取值:object):
        '交付一条。观察者抛错只记一条警告'
        try:
            观察者.监听(取值)
        except Exception as 错误:
            观察者.报告(错误)
