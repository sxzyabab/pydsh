'代码托管提供方注册表。同一变更请求的监视方共用一条轮询'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
if 仅类型检查:
    from ...依赖.cordis import 上下文
lazy from ...基础设施.通用工具 import 当前毫秒
lazy from dataclasses import dataclass as 数据类
lazy from ...工具.线程调度 import 线程调度器
lazy from ...依赖.cordis import 服务
lazy from ...工具.超时 import 定时器延迟上限毫秒
lazy from . import (
    键,
    调度,
)
lazy from .键 import 变更请求键工具
lazy from .调度 import (
    托管失败工具,托管失败,托管要登录,托管过大,托管已变,托管找不到,
    托管不支持,托管不可用,托管未定,托管被拒,
)

__all__=[
    '变更请求键工具','代码托管插件',
    '托管失败','托管要登录','托管过大','托管已变','托管找不到',
    '托管不支持','托管不可用','托管未定','托管被拒',
    '托管失败工具',
]

@数据类(frozen=True)
class 轮询间隔:
    '校验后的代码托管轮询间隔'
    活跃间隔毫秒:int
    空闲间隔毫秒:int
    最大退避毫秒:int
    抓取超时毫秒:int

默认间隔=轮询间隔(30000,120000,600000,30000)

@数据类(frozen=True)
class 家族登记:
    '一个家族的提供方和正在调用它的线程。在途集合按这份登记的身份改'
    提供方:dict
    在途:set

@数据类(frozen=True)
class 变更监视:
    '一条变更请求的轮询。到期、失败次数和最新结果按这份监视的身份改'
    监视键:str
    引用:dict
    监听:set
    最新:object
    到期毫秒:object
    失败次数:int

class 代码托管插件(服务):
    '一个家族同时最多一次抓取，抓取把该家族已到期的变更请求打成一批'
    def __init__(自身,上下文:上下文,配置:dict|None=None):
        '校验间隔后开始轮询。配置缺省项用默认间隔'
        super().__init__(上下文,'forge')
        活跃=默认间隔.活跃间隔毫秒
        空闲=默认间隔.空闲间隔毫秒
        退避=默认间隔.最大退避毫秒
        抓取=默认间隔.抓取超时毫秒
        if 配置 is not None:
            if 'activeIntervalMs' in 配置:
                活跃=配置['activeIntervalMs']
            if 'idleIntervalMs' in 配置:
                空闲=配置['idleIntervalMs']
            if 'maxBackoffMs' in 配置:
                退避=配置['maxBackoffMs']
            if 'fetchTimeoutMs' in 配置:
                抓取=配置['fetchTimeoutMs']
        for 字段名,间隔值 in (
            ('activeIntervalMs',活跃),
            ('idleIntervalMs',空闲),
            ('maxBackoffMs',退避),
            ('fetchTimeoutMs',抓取),
        ):
            if isinstance(间隔值,bool) or not isinstance(间隔值,int) or 间隔值<=0 or 间隔值>定时器延迟上限毫秒:
                raise RuntimeError(f'forge：{字段名} 必须是不大于 {定时器延迟上限毫秒} 的正整数')
        if 退避<活跃:
            raise RuntimeError('forge：maxBackoffMs 必须大于或等于 activeIntervalMs')
        自身.配置=轮询间隔(活跃,空闲,退避,抓取)
        自身.锁=threading.RLock()
        自身.提供方表={}#家族名 → 家族登记
        自身.监视表={}#监视键 → 变更监视
        自身.抓取中=set()
        自身.定时器=None
        def 装停止():
            '卸下时停轮询'
            def 拆():
                '停还没触发的定时器。已经在抓的那一轮照常结算'
                with 自身.锁:
                    定时=自身.定时器
                    自身.定时器=None
                if 定时 is not None and 定时[0] is not None:
                    定时[0]()
            return 拆
        上下文.副作用(装停止)

    def 注册(自身,提供方:dict)->object:
        '登记一个家族的提供方，返回拆除器'
        def 装()->可调用:
            '占住家族并立刻到期已有监视'
            家族=提供方['forge']
            with 自身.锁:
                if 家族 in 自身.提供方表:
                    raise RuntimeError(f'forge: a provider for "{家族}" is already registered')
                自身.提供方表[家族]=家族登记(提供方,set())
                现在=自身._现在()
                for 监视 in 自身.监视表.values():
                    if 监视.引用['repository']['forge']==家族:
                        object.__setattr__(监视,'到期毫秒',现在)#冻结记录按身份认这一条监视
            自身._通知提供方变化(家族)
            自身.安排()
            def 拆():
                '撤回提供方，在途监视收到不可用'
                with 自身.锁:
                    登记=自身.提供方表.pop(家族,None)
                if 登记 is None:
                    return
                失败=自身._缺失(家族)
                with 自身.锁:
                    待结算=[监视 for 监视 in 自身.监视表.values() if 监视.引用['repository']['forge']==家族]
                for 监视 in 待结算:
                    自身._结算(监视,失败,None)
                自身._通知提供方变化(家族)
                自身.安排()
            return 拆
        return 自身.上下文.副作用(装)

    def 从远端找仓库(自身,网址:object)->object|None:
        '第一个认领该 Git 远端的提供方返回仓库，否则 None'
        with 自身.锁:
            登记表=list(自身.提供方表.values())
        for 登记 in 登记表:
            仓库=登记.提供方['repositoryFromRemote'](网址)
            if 仓库 is not None:
                return 仓库
        return None

    def 从网址找变更请求(自身,网址:object)->object|None:
        '第一个认领该网页的提供方返回引用，否则 None'
        with 自身.锁:
            登记表=list(自身.提供方表.values())
        for 登记 in 登记表:
            引用=登记.提供方['changeRequestFromUrl'](网址)
            if 引用 is not None:
                return 引用
        return None

    def 变更请求网址(自身,引用:dict)->object:
        '已登记家族的规范网页'
        return 自身._提供方(引用)['changeRequestUrl'](引用)

    def 按头查找(自身,仓库:dict,分支:object,信号:object)->object:
        '打开的、头为该分支的变更请求。排除默认分支与 fork'
        登记=自身._登记(仓库['forge'])
        return 自身._调用(登记,信号,lambda 提供方,操作信号:提供方['findByHead'](仓库,分支,操作信号))

    def 就绪(自身,仓库:dict,信号:object)->object:
        '当前凭据能否到达该宿主'
        登记=自身._登记(仓库['forge'])
        return 自身._调用(登记,信号,lambda 提供方,操作信号:提供方['readiness'](仓库['host'],操作信号))

    def 标为可评审(自身,引用:dict,信号:object)->object:
        '草稿改为可评审。若正在监视则马上再抓一次'
        登记=自身._登记(引用['repository']['forge'])
        失败=自身._调用(登记,信号,lambda 提供方,操作信号:提供方['markReady'](引用,操作信号))
        自身.刷新(引用)
        return 失败

    def 合并(自身,引用:dict,请求:object,信号:object)->object:
        '头仍是请求里的提交时合并。若正在监视则马上再抓一次'
        登记=自身._登记(引用['repository']['forge'])
        失败=自身._调用(登记,信号,lambda 提供方,操作信号:提供方['merge'](引用,请求,操作信号))
        自身.刷新(引用)
        return 失败

    def 抓取检查(自身,引用:dict,信号:object)->object:
        '按需读完整检查。提供方没有该方法时返回不可用'
        登记=自身._登记(引用['repository']['forge'])
        def 动作(提供方:dict,当前信号:object)->object:
            方法=提供方.get('fetchChecks')
            if 方法 is None:
                return 托管不可用('此提供方不支持完整的检查读取')
            return 方法(引用,当前信号)
        return 自身._调用(登记,None,动作)

    def 差异(自身,引用:dict,信号:object)->object:
        '宿主算出的统一差异，路径带 a/ 与 b/ 前缀'
        登记=自身._登记(引用['repository']['forge'])
        return 自身._调用(登记,信号,lambda 提供方,操作信号:提供方['diff'](引用,操作信号))

    def 提交评审(自身,引用:dict,请求:object,信号:object)->object:
        '发表评论或完成评审。不支持时返回 unsupported'
        登记=自身._登记(引用['repository']['forge'])
        def 动作(提供方:dict,当前信号:object)->object:
            方法=提供方.get('submitReview')
            if 方法 is None:
                return 托管失败工具.成结果(托管不支持('此提供方不支持提交评审'))
            return 方法(引用,请求,当前信号)
        结果=自身._调用(登记,信号,动作)
        自身.刷新(引用)
        return 结果

    def 文件文本(自身,引用:dict,提交:object,路径:object,信号:object)->object:
        '读取该仓库某次提交上的文件文本'
        登记=自身._登记(引用['repository']['forge'])
        return 自身._调用(登记,信号,lambda 提供方,操作信号:提供方['fileText'](引用,提交,路径,操作信号))

    def 文件网址(自身,引用:dict,提交:object,路径:object)->object:
        '该文件在该提交上的网页'
        return 自身._提供方(引用)['fileUrl'](引用,提交,路径)

    def 监视(自身,引用:dict,监听:可调用)->object:
        '第一个监视方立刻开始轮询。返回停止这一次监视的可调用对象'
        监视键=变更请求键工具.变更请求键(引用)
        def 装()->可调用:
            '加入监听。最后一个离开时停止这条监视'
            with 自身.锁:
                监视=自身.监视表.get(监视键)
                if 监视 is None:
                    监视=变更监视(监视键,引用,set(),None,自身._现在(),0)
                    自身.监视表[监视键]=监视
            自身.安排()
            with 自身.锁:
                监视.监听.add(监听)
            def 拆():
                '卸掉这个监听。没有监听了就删掉监视'
                with 自身.锁:
                    监视.监听.discard(监听)
                    if len(监视.监听)==0 and 自身.监视表.get(监视键) is 监视:
                        del 自身.监视表[监视键]
                自身.安排()
            return 拆
        return 自身.上下文.副作用(装)

    def 刷新(自身,引用:dict):
        '正在监视时立刻到期。已经在抓的，这一轮结束后再抓一次'
        监视键=变更请求键工具.变更请求键(引用)
        with 自身.锁:
            监视=自身.监视表.get(监视键)
            if 监视 is None:
                return
            object.__setattr__(监视,'到期毫秒',自身._现在())#冻结记录按身份认这一条监视
        自身.安排()

    def 获取最新(自身,引用:dict)->object|None:
        '最近一次轮询结果。还没有结果或没有监视时为 None'
        with 自身.锁:
            监视=自身.监视表.get(变更请求键工具.变更请求键(引用))
            if 监视 is None:
                return None
            return 监视.最新

    def _提供方(自身,引用:dict)->dict:
        return 自身._登记(引用['repository']['forge']).提供方

    def _登记(自身,家族:object)->家族登记:
        with 自身.锁:
            登记=自身.提供方表.get(家族)
        if 登记 is None:
            raise RuntimeError('forge: '+自身._缺失(家族).消息)
        return 登记

    def _缺失(自身,家族:object)->托管不可用:
        return 托管不可用(f'没有为 "{家族}" 登记提供方')

    def _现在(自身)->int:
        return 当前毫秒()

    def _调用(自身,登记:家族登记,信号:object,动作:可调用)->object:
        '提供方调用期间记在在途集合里'
        登记.在途.add(threading.get_ident())
        try:
            结果=动作(登记.提供方,信号)
            return 结果
        finally:
            登记.在途.discard(threading.get_ident())

    def _通知提供方变化(自身,家族:object):
        try:
            自身.上下文.parallel('forge/providers-changed',家族)
        except Exception as 错误:
            自身.上下文.logger.warn('forge：提供方变更监听失败：'+str(错误))

    def 安排(自身):
        '按最早到期时间重设定时器'
        #先摘掉旧定时器，再找最早到期且没在抓的监视
        with 自身.锁:
            if 自身.定时器 is not None:
                旧槽=自身.定时器
                自身.定时器=None
            else:
                旧槽=None
            下一=None
            for 监视 in 自身.监视表.values():
                家族=监视.引用['repository']['forge']
                if 监视.到期毫秒 is None or 家族 in 自身.抓取中:
                    continue
                if 下一 is None or 监视.到期毫秒<下一:
                    下一=监视.到期毫秒
            if 下一 is None:
                槽=None
            else:
                延迟毫秒=max(0,下一-自身._现在())
                if 延迟毫秒<=0:
                    延迟毫秒=1#排期不接受非正延迟，已到期改为尽快
                槽=[None]#定时器槽；自身.定时器按身份共享这个单元，不能换成 nonlocal
                自身.定时器=槽
        #锁外取消旧的，再排下一次；身份对不上就取消这次
        if 旧槽 is not None and 旧槽[0] is not None:
            旧槽[0]()
        if 槽 is None:
            return
        取消=线程调度器.排期(延迟毫秒,自身._到点)
        with 自身.锁:
            if 自身.定时器 is 槽:
                槽[0]=取消
                取消=None
        if 取消 is not None:
            取消()

    def _到点(自身):
        with 自身.锁:
            自身.定时器=None
        自身._轮询()

    def _轮询(自身):
        现在=自身._现在()
        到期={}
        with 自身.锁:
            for 监视 in 自身.监视表.values():
                家族=监视.引用['repository']['forge']
                if 监视.到期毫秒 is None or 监视.到期毫秒>现在 or 家族 in 自身.抓取中:
                    continue
                到期.setdefault(家族,[]).append(监视)
            for 家族 in 到期:
                自身.抓取中.add(家族)
                for 监视 in 到期[家族]:
                    object.__setattr__(监视,'到期毫秒',None)#这一轮开始抓，身份仍是表里那条
        for 家族,监视批 in 到期.items():
            threading.Thread(target=自身._抓取,args=(家族,监视批),daemon=True).start()
        自身.安排()

    def _抓取(自身,家族:object,监视批:list):
        '抓一个家族的一批。失败记成不可用，不把异常抛出定时器'
        #取出提供方并抓这一批；异常收成不可用
        失败=None
        结果表=None
        with 自身.锁:
            登记=自身.提供方表.get(家族)
        try:
            if 登记 is None:
                失败=自身._缺失(家族)
            else:
                引用表=[监视.引用 for 监视 in 监视批]
                结果表=自身._调用(登记,None,lambda 提供方,操作信号:提供方['fetch'](引用表,操作信号))
        except Exception as 错误:
            #提供方各自的命令错误不进这个包，抓取线程只负责把这一批收成不可用
            失败=托管不可用(str(错误))
        finally:
            with 自身.锁:
                自身.抓取中.discard(家族)
        #提供方已经换掉就不再结算
        with 自身.锁:
            仍是当前=登记 is not None and 自身.提供方表.get(家族) is 登记
        if not 仍是当前:
            自身.安排()
            return
        #逐条结算；监视已经卸掉的跳过
        for 监视 in 监视批:
            with 自身.锁:
                if 自身.监视表.get(监视.监视键) is not 监视:
                    continue
                刷新时刻=监视.到期毫秒
            if 失败 is not None:
                一项=失败
            elif 结果表 is None or 监视.监视键 not in 结果表:
                一项=托管不可用('提供方没有返回 '+str(监视.监视键)+' 的结果')
            else:
                一项=结果表[监视.监视键]
            自身._结算(监视,一项,刷新时刻)
        自身.安排()

    def _结算(自身,监视:变更监视,结果:object,刷新时刻:object):
        '写入最新结果，并按节奏计算下一次到期'
        取到=自身._现在()
        if isinstance(结果,托管失败):
            object.__setattr__(监视,'失败次数',监视.失败次数+1)#冻结记录按身份认这一条监视
            更新={'key':监视.监视键,'fetchedAt':取到,'failure':托管失败工具.成失败字典(结果)}
        else:
            object.__setattr__(监视,'失败次数',0)#冻结记录按身份认这一条监视
            更新={'key':监视.监视键,'fetchedAt':取到,'snapshot':结果}
        if isinstance(结果,托管失败):#这一次是失败
            延迟=min(自身.配置.最大退避毫秒,自身.配置.活跃间隔毫秒*(2**监视.失败次数))
        elif 结果['state']=='merged':#合并后不再轮询
            延迟=None
        elif 结果['state']=='closed':#关闭后仍看会不会重开
            延迟=自身.配置.空闲间隔毫秒
        elif 结果['checksRollup']=='pending' or 结果['mergeability']=='unknown':#还在变
            延迟=自身.配置.活跃间隔毫秒
        else:
            延迟=自身.配置.空闲间隔毫秒#已经安定
        with 自身.锁:
            object.__setattr__(监视,'最新',更新)
            if 刷新时刻 is not None:
                object.__setattr__(监视,'到期毫秒',刷新时刻)#这一轮开始后又有人要求刷新
            elif 延迟 is None:
                object.__setattr__(监视,'到期毫秒',None)
            else:
                object.__setattr__(监视,'到期毫秒',取到+延迟)
            监听表=list(监视.监听)
        for 监听 in 监听表:
            try:
                监听(更新)
            except Exception as 错误:
                自身.上下文.logger.warn('forge：变更请求监听失败：'+str(错误))

default=代码托管插件
