'经授权 Host 渲染与既有 PDF 正文支撑的 Office 预览登记'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..服务.标签寿命 import 保留文档标签
lazy from ..面板.失败行 import 失败行
lazy from .缓存 import Office预览缓存
lazy from .存储 import Office存储
lazy from .面 import office面
lazy from ..pdf import pdf体登记#PDF 存储与注入
lazy from ..pdf.pdf体 import pdf面板#Office 共用的 PDF 正文
lazy from .Office正文 import 办公正文
lazy from .字体提示 import 字体动作
lazy from . import (
    Office正文,
    字体提示,
    存储,
    样式_办公正文,
    缓存,
    面,
)
if 仅类型检查:
    from ....依赖.cordis import 上下文
    from ..配置 import 办公上限

__all__=['登记']
扩展名=['doc','docx','ppt','pptx']
实现键='@deepseek-ai/dsh-client-ui-sidebar-documentpreview/office'

def 登记(上下文:上下文,上限:办公上限):
    '以版本化 PDF 复用与缺字体提示登记 Office 预览。上限含缓存条目与并发'
    def 标题()->str:
        '实现名。是 Office 文档'
        return 'Office 文档'
    def 不可用读(文件:object,信号:object):
        '服务没挂上时拒绝'
        raise RuntimeError('Office 预览不可用。请在运行 DeepSeek Harness 的主机上启用文档预览服务。')
    当前读=[不可用读]#可变读
    def 登记类型()->object:
        '挂预览类型'
        return 上下文.documentPreviews.register({
            'id':实现键,
            'extensions':扩展名,
            'binaryExtensions':扩展名,
            'priority':'builtin',
            'title':标题,
            'loading':'renderer',#渲染器加载
            'wrap':False,
        })
    上下文.副作用(登记类型)#寿命
    Office存储表={}
    def 取(会话标识:object)->Office存储:
        '这一会话的 Office 缓存，第一次用时才建'
        if 会话标识 not in Office存储表:
            Office存储表[会话标识]=Office存储(上下文)
        return Office存储表[会话标识]
    def 忘掉(会话标识:object):
        '丢掉这一会话的 Office 缓存'
        Office存储表.pop(会话标识,None)
    def 会话拆除(派发对象:object,会话:object):
        '丢掉这一会话的 Office 缓存'
        忘掉(会话.id)
    上下文.监听('session/disposed',会话拆除)
    保留标签=保留文档标签(上下文)
    def 描述失败(失败信息:object)->str:
        '工作区失败走文档预览中文，其余带上消息'
        if isinstance(失败信息,dict) and 'code' in 失败信息:
            return 失败行(失败信息)
        原文=失败信息.get('message') if isinstance(失败信息,dict) else str(失败信息)
        return f'读取失败：{原文}'
    def 读当前(文件:object,信号:object)->object:
        '当前这份读取。连接重置后会换成新缓存'
        return 当前读[0](文件,信号)
    面=office面(读当前,描述失败)
    def 登记动作()->object:
        '挂缺字体动作'
        def 动作注入(会话标识:object,*位置参数:object)->dict:
            '缺字体动作看到这一会话的 Office 缓存'
            实例=取(会话标识)
            return {'存储':实例}
        def 登记动作项()->object:
            '登记缺字体动作'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document.action','key':实现键,'inject':动作注入,
            },字体动作)
        return 上下文.slots.inject('sidebar.right.tab.document.action',登记动作项)
    上下文.副作用(登记动作)
    def 注入(会话标识:object,*位置参数:object)->dict:
        '正文注入'
        实例=取(会话标识)
        基=面(会话标识,实例)
        def 保留(标签标识:object):
            '保留至忘记'
            保留标签(标签标识,实例.遗忘)
        基['retainTab']=保留
        基['存储']=实例
        return 基
    def 登记正文()->object:
        '挂 Office 正文槽'
        def 登记正文项()->object:
            '登记 Office 正文'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document',
                'key':实现键,
                'children':{'sidebar.right.tab.document.office.pdf':{
                    'kind':'keyed','scope':'session',
                }},
                'inject':注入,
            },办公正文)
        return 上下文.slots.inject('sidebar.right.tab.document',登记正文项)
    上下文.副作用(登记正文)#寿命
    def 登记pdf槽()->object:
        '把既有 PDF 正文挂进 Office 自己的子槽，不另造产品回退'
        呈现=pdf体登记(上下文)
        def 登记()->object:
            '登记 office 实现键下的 PDF 页'
            return 上下文.slots.register({
                'name':'sidebar.right.tab.document.office.pdf',
                'key':实现键,
                **呈现,
            },pdf面板)
        return 上下文.slots.inject('sidebar.right.tab.document.office.pdf',登记)
    上下文.副作用(登记pdf槽)
    Office预览缓存
