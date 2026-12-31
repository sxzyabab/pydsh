'经已有会话写入、与提供方无关的耐久翻译。翻译表按会话和身份记下还在写的尝试。身份键由提供方、原文、语言和配方合成'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from threading import Event as 完成事件,Lock as 互斥锁,get_ident as 获取线程标识
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from ...工具.值 import json值工具
lazy from ...内核.会话 import 插件记录工具,会话事件
lazy from ...会话.会话持久化 import 会话持久化未找到错误
lazy from .异常 import 翻译错误,翻译会话未激活
lazy from .类型 import 翻译身份,翻译结果记录
if 仅类型检查:
    from ...依赖.cordis import 上下文
__all__=['翻译存储','翻译日志']


class 翻译日志:
    '一次缓存未命中的翻译尝试：分派前记请求，返回前记结果'
    def __init__(自身,追加:可调用):
        '追加接收记录类型与记录数据，经耐久读回校验后返回序号'
        自身.追加=追加

    def 记录请求(自身,身份:翻译身份,元数据:dict|None=None)->int:
        '把请求身份与可选提供方元数据写进会话，返回请求序号'
        return 自身.追加(翻译存储.请求类型,身份.成请求记录(元数据))

    def 记录结果(自身,请求序号:int,文本:str):
        '把成功译文写进会话，返回前必须耐久读回对上'
        自身.追加(翻译存储.结果类型,翻译结果记录(请求序号,文本).转字典())


class 翻译存储:
    '命中缓存不需要活动会话；未命中才走当前写入者'
    请求类型='plugin:translator/request'
    结果类型='plugin:translator/result'

    def __init__(自身,上下文:上下文):
        '同一身份的并发尝试串成一队，卸载时等其他线程写完'
        自身.上下文=上下文
        自身.翻译表={}
        自身.表锁=互斥锁()

        def 登记()->可调用:
            '交出卸载时等待在途翻译的拆除器'
            def 等待在途翻译():
                '不等待调用拆除的那条线程，避免死锁'
                本线程=获取线程标识()
                with 自身.表锁:
                    待等=list(自身.翻译表.values())
                for 完成门,线程 in 待等:
                    if 线程!=本线程:
                        完成门.wait()
            return 等待在途翻译

        上下文.副作用(登记)

    def 运行翻译(自身,标识:object,身份:翻译身份,操作:可调用)->str:
        '先读缓存；未命中要求活动会话，写完并读回对上才返回'
        #占住这个缓存键，同键的上一次尝试先结束
        持久化=自身.上下文.获取服务('sessionPersistence')
        缓存键=紧凑json编码([标识,身份.生成身份键()])
        完成=完成事件()
        线程=获取线程标识()
        with 自身.表锁:
            先前=自身.翻译表[缓存键] if 缓存键 in 自身.翻译表 else None
            自身.翻译表[缓存键]=(完成,线程)
        写入=[]
        try:
            if 先前 is not None and 先前[1]!=线程:
                先前[0].wait()
            if 持久化 is None:
                raise 自身.构造需要会话错误()

            def 当前():
                '持久化实例被换掉就不再使用旧身份'
                现在=自身.上下文.获取服务('sessionPersistence')
                if 现在 is None or getattr(现在,'identity',None) is not 持久化.identity:
                    raise 自身.构造需要会话错误()

            try:
                #读缓存；未命中要求活动会话，写完再读回
                当前()
                if 持久化.观察(标识) is None:
                    raise 自身.构造需要会话错误()
                当前()
                缓存=自身.查找译文(标识,身份,持久化,当前)
                当前()
                if 缓存 is not None:
                    return 缓存
                会话们=自身.上下文.获取服务('sessions')
                会话=None if 会话们 is None else 会话们.获取(标识)
                if 会话们 is None or 会话 is None:
                    raise 翻译会话未激活('未命中缓存的翻译需要一份活动会话')

                def 活着():
                    '活动会话对象被换掉则停止写入'
                    当前()
                    现在会话们=自身.上下文.获取服务('sessions')
                    if 现在会话们 is None or 现在会话们.获取(标识) is not 会话:
                        raise 自身.构造需要会话错误()

                def 追加(类型:str,数据:dict)->int:
                    '写入、冲洗、再读回一条，对不上就当存储无效'
                    完成门=完成事件()
                    写入.append(完成门)
                    try:
                        活着()
                        序号=会话.追加记录(类型,数据)
                        会话们.冲洗(会话)
                        活着()
                        读回事件=自身.读取事件(标识,持久化,活着,序号,1)
                        活着()
                        记录=None if len(读回事件)==0 else 插件记录工具.解析插件记录(读回事件[0])
                        if 记录 is None or 记录['type']!=类型 or not json值工具.深相等json(读回事件[0].数据,数据):
                            raise 自身.构造无效错误()
                        return 序号
                    except Exception as 错误:
                        自身.转换存储错误(错误)
                    finally:
                        完成门.set()

                return 操作(翻译日志(追加))
            except Exception as 错误:
                自身.转换存储错误(错误)
        finally:
            #等本次写入的门，再把自己移出翻译表
            for 完成门 in 写入:
                完成门.wait()
            with 自身.表锁:
                当前项=自身.翻译表[缓存键] if 缓存键 in 自身.翻译表 else None
                if 当前项 is not None and 当前项[0] is 完成:
                    del 自身.翻译表[缓存键]
            完成.set()

    def 读取事件(自身,标识:object,持久化:object,当前:可调用,起点:int=0,条数:int|None=None)->list:
        '打开只读句柄，读完即关'
        当前()
        with 持久化.打开(标识,'read') as 句柄:
            当前()
            读回结果=句柄.读取事件切片(起点,条数)
            当前()
            return [会话事件.从原始(记录) for 记录 in 读回结果['events']]

    def 查找译文(自身,标识:object,身份:翻译身份,持久化:object,当前:可调用)->str|None:
        '同一身份保留最后一条成功译文'
        请求表={}
        结果表={}
        for 事件 in 自身.读取事件(标识,持久化,当前):
            记录=插件记录工具.解析插件记录(事件)
            if 记录 is not None and 记录['type']==自身.请求类型:
                请求表[记录['seq']]=翻译身份.从请求记录(记录['data'])
            if 记录 is None or 记录['type']!=自身.结果类型:
                continue
            结果记录=翻译结果记录.解析(记录['data'])
            序号=结果记录.请求序号
            if 序号 not in 请求表:
                raise 自身.构造无效错误()
            请求=请求表[序号]
            结果表[请求.生成身份键()]=结果记录.文本
        目标键=身份.生成身份键()
        if 目标键 not in 结果表:
            return None
        return 结果表[目标键]

    def 构造需要会话错误(自身)->翻译错误:
        '没有可复用的耐久会话'
        return 翻译错误('翻译需要一份已有的耐久会话')

    def 构造无效错误(自身)->翻译错误:
        '已存记录读不回来或对不上'
        return 翻译错误('已存翻译记录无效或不可用')

    def 转换存储错误(自身,错误:object):
        '未找到会话改成需要会话；翻译错误原样抛出；其余存储失败收成无效'
        if isinstance(错误,会话持久化未找到错误):
            raise 自身.构造需要会话错误()
        if isinstance(错误,翻译错误):
            raise 错误
        raise 自身.构造无效错误()
