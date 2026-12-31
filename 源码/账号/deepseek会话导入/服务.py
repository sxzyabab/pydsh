'宿主插件。导入服务挂在上下文上，界面直接调用它，不经线路'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from threading import Event as 事件门闩,Lock as 锁
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from uuid import uuid4 as 生成uuid4
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from ...工具.线程调度 import 默认等待毫秒
lazy from .协议 import 服务名
lazy from .导入 import 导入依赖,导入导出压缩包,导入请求,导入限额,导入工作区
if 仅类型检查:
    from ...依赖.cordis import 上下文
    from .导入 import 导入结果
__all__=['导入服务','deepseek会话导入插件','导入配置']


class 导入配置(BaseModel):
    '一次导入的四项上限。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    最大会话数:int=Field(1000,alias='maxSessions',ge=1,description='一次导入最多写入多少份会话，按导出索引里最近更新的来选')
    最大上传字节:int=Field(512*1024*1024,alias='maxUploadBytes',ge=1,description='一次导入的最大字节数，整包导入期间留在内存里')
    最大条目字节:int=Field(256*1024*1024,alias='maxEntryBytes',ge=1,description='单条声明的解压大小上限')
    最大标题字节:int=Field(80,alias='maxTitleBytes',ge=1,description='导入标题的 UTF-8 字节上限')


class 导入占位:
    '这一次导入占住的唯一槽。停止门闩给卸下和关掉对话框用，结束门闩等这次不再落盘'
    def __init__(自身):
        '两个门闩都还没置位'
        自身.停止门闩=事件门闩()
        自身.结束门闩=事件门闩()


class 导入服务(服务):
    '同一时间只跑一次导入，并回答界面要的限额'
    def __init__(自身,上下文:上下文,配置值:导入配置):
        '以 deepseekChatImport 登记服务'
        super().__init__(上下文,服务名)
        自身.上下文=上下文
        自身.配置=配置值
        自身.互斥锁=锁()
        自身.进行中=None

    def 读取限额(自身)->导入限额:
        '界面开对话框时要的上传上限，也带出一次导入会用的其余限额'
        return 导入限额(
            最大会话数=自身.配置.最大会话数,
            最大上传字节=自身.配置.最大上传字节,
            最大条目字节=自身.配置.最大条目字节,
            最大标题字节=自身.配置.最大标题字节,
        )

    def 认领(自身)->导入占位|None:
        '占住槽。已经有一次在跑时没有结果'
        with 自身.互斥锁:
            if 自身.进行中 is not None:
                return None
            占位=导入占位()
            自身.进行中=占位
            return 占位

    def 释放(自身,占位:导入占位):
        '放开槽。卸下那边等的就是这一下'
        with 自身.互斥锁:
            if 自身.进行中 is 占位:
                自身.进行中=None
        占位.结束门闩.set()

    def 停下(自身):
        '卸下时停掉正在写的那一次，并等到它不再落盘'
        with 自身.互斥锁:
            占位=自身.进行中
        if 占位 is None:
            return
        占位.停止门闩.set()
        #线程无法被强杀，等到上限只能报告。拆除路径不许抛，否则整棵树拆不掉
        if 占位.结束门闩.wait(默认等待毫秒/1000.0) is not True:
            自身.上下文.日志.警告('deepseek-chat-import: 导入线程在等待上限内没有结束')

    def 导入压缩包(自身,压缩字节:bytes,工作区实体:object,进度:可调用,占位:导入占位)->导入结果:
        '把一份导出压缩包写进这个工作区实体'
        上下文=自身.上下文

        def 检测工作区仍在(标识:str)->bool:
            '注册表里还有这个工作区。导入中途被删掉时，下一次写入之前就停'
            return 上下文.workspaceRegistry[标识] is not None

        def 记录警告(消息:str):
            '跳过的对话和没存下的图片'
            上下文.日志.警告(消息)

        def 挂接会话(会话标识:str,实体:object=工作区实体):
            '把已存会话记进这个工作区'
            实体.挂接会话(会话标识)

        def 生成新标识()->str:
            '会话、消息和工具调用各自一个新标识'
            return str(生成uuid4())

        #投影缓存与附件都是可选服务：没有它们，导入照样能写会话，只是图片变成合成文件卡
        依赖=导入依赖(
            上下文.sessionPersistence,
            上下文.get('sessionProjectionCache'),
            上下文.get('attachments'),
            检测工作区仍在,
            生成新标识,
            记录警告,
            占位.停止门闩,
        )
        return 导入导出压缩包(依赖,导入请求(
            压缩字节,
            导入工作区(工作区实体.标识,工作区实体.路径,挂接会话),
            自身.读取限额(),
            进度,
        ))


class deepseek会话导入插件:
    '挂上导入服务。卸下时停掉还在写的那一次'
    依赖=['sessionPersistence','workspaceRegistry']
    Config=导入配置

    def __init__(自身,上下文:上下文,配置值:导入配置):
        '记下上下文与已校验的配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '安装导入服务，并登记卸下时要执行的停止动作'
        导入服务实例=导入服务(自身.上下文,自身.配置值)

        def 挂服务()->可调用:
            '拆除器就是停下本身：置位停止并等到这次不再落盘'
            return 导入服务实例.停下

        自身.上下文.副作用(挂服务,'deepseek-chat-import: running import')

default=deepseek会话导入插件
