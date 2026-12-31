'''面向桌面的实验性原生 Office 只读预览。

原生 DOCX、XLSX、PPTX 预览支持选择、缩放、滚动和演示播放。
原生渲染不可用或格式不支持时，沿用现有的 PDF 与表格回退。'''
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import threading
lazy import uuid
lazy from pydantic import BaseModel,ConfigDict,Field
lazy from ...依赖.cordis import 服务
lazy from .类型 import 原生格式表, 预览会话, 预览失败, 格式路由
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    'office预览插件','office预览服务','原生格式表','预览会话','预览失败','格式路由',
    '回退表','office预览配置',
]

回退表={'xlsx':'table','xls':'table','docx':'pdf','doc':'pdf','pptx':'pdf','ppt':'pdf'}#原生不可用时的回退


class office预览配置(BaseModel):
    'Office 预览的配置。缺席的键取默认值，未知键拒绝'
    model_config=ConfigDict(extra='forbid',populate_by_name=True,frozen=True)
    原生预览:bool=Field(True,alias='enableNative',description='是否优先用原生帧接收器')
    空闲超时毫秒:int=Field(120000,alias='idleTimeoutMs',gt=0,description='预览空闲多久后关闭')


class office预览服务(服务):
    '一份文档的原生只读预览。原生不可用时交给回退'

    def __init__(自身,上下文:上下文,配置值:office预览配置):
        '登记服务'
        super().__init__(上下文,'officePreview')
        自身.配置=配置值
        自身._会话={}
        自身._锁=threading.Lock()

    def 格式路由(自身,路径:str)->格式路由:
        '按扩展名决定原生预览还是回退'
        扩展=路径.rsplit('.',1)[-1].lower() if '.' in 路径 else ''
        if 扩展 in 原生格式表 and 自身.配置.原生预览:
            帧转发=自身.ctx.获取服务('frameForwarding',False)
            if 帧转发 is not None and 帧转发.能力().支持:
                return 格式路由('native',扩展,None)
            原因='当前宿主不提供原生帧接收器'
            return 格式路由('fallback',扩展,回退表.get(扩展),原因)
        return 格式路由('fallback',扩展,回退表.get(扩展),'格式不在原生预览范围内')

    def 打开(自身,路径:str)->预览会话:
        '打开一份文档的原生预览，交回会话。失败时说明原因'
        路由=自身.格式路由(路径)
        标识=str(uuid.uuid4())
        if 路由.方式!='native':
            会话=预览会话(标识,路径,路由.方式,None,None,预览失败('capture-unavailable',路由.原因))
            自身._记下(会话)
            return 会话
        帧转发=自身.ctx.获取服务('frameForwarding',False)
        通道,_渲染端=帧转发.通道()
        会话=预览会话(标识,路径,'native',通道.接收标识,None,None)
        自身._记下(会话)
        return 会话

    def 关闭(自身,标识:str):
        '关闭预览并释放原生会话'
        with 自身._锁:
            会话=自身._会话.pop(标识,None)
        if 会话 is None or 会话.接收标识 is None:
            return
        帧转发=自身.ctx.获取服务('frameForwarding',False)
        if 帧转发 is not None:
            帧转发.关闭通道(会话.接收标识)

    def 原生不可用(自身,标识:str,原因:str)->预览会话|None:
        '原生帧不可用时切到回退'
        with 自身._锁:
            会话=自身._会话.get(标识)
            if 会话 is None:
                return None
            扩展=会话.路径.rsplit('.',1)[-1].lower() if '.' in 会话.路径 else ''
            下一=预览会话(
                会话.标识,会话.路径,'fallback',None,回退表.get(扩展),预览失败('capture-failed',原因),
            )
            自身._会话[标识]=下一
        if 会话.接收标识 is not None:
            帧转发=自身.ctx.获取服务('frameForwarding',False)
            if 帧转发 is not None:
                帧转发.关闭通道(会话.接收标识)
        return 下一

    def 列出(自身)->tuple:
        '当前打开的预览'
        with 自身._锁:
            return tuple(自身._会话.values())

    def _记下(自身,会话:预览会话):
        '记下会话'
        with 自身._锁:
            自身._会话[会话.标识]=会话


class office预览插件:
    '在宿主组合上挂载 Office 预览服务'
    Config=office预览配置

    def __init__(自身,上下文:上下文,配置值:office预览配置):
        '记下上下文与已校验配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        '登记服务'
        自身.上下文.officePreview=office预览服务(自身.上下文,自身.配置值)


default=office预览插件
