from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..服务.远程过程调用 import 宿主文件,工作区文件作用域
lazy from .超文本体 import 超文本体,超文本面板,新建超文本面板,所有样式
lazy from . import (
    基础文档,
    字节,
    引导,
    打包,
    读取相对,
    超文本体,
    样式_超文本体,
)
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['超文本体标识','超文本体定义','登记','超文本体','超文本面板','新建超文本面板','所有样式','样式_超文本体']
超文本体标识='@deepseek-ai/dsh-client-ui-sidebar-documentpreview/html'


def 超文本体定义(标题:可调用)->dict:
    '描述内置 HTML 渲染器的文件类型与加载模式'
    return {
        'id':超文本体标识,
        'extensions':['html','htm'],
        'priority':'builtin',
        'title':标题,
        'loading':'bytes-complete',
        'wrap':False,
    }


def 登记(上下文:上下文,配置:object=None):
    '登记 HTML 元数据与正文'

    def 标题()->str:
        '实现名。是 HTML'
        return 'HTML'
    def 登记元数据()->object:
        '挂 HTML 元数据'
        return 上下文.documentPreviews.register(超文本体定义(标题))

    上下文.副作用(登记元数据)#寿命

    def 挂正文()->object:
        '正文进文档子槽'

        def 登记正文()->object:
            '登记 HTML 正文'
            def 注入(*位置参数:object)->dict:
                '绑定关联读取与交互预览开关'
                def 关联读取(地址:str,相对路径:str)->dict:
                    '经 Host 相对根 HTML 读取依赖'
                    文件=宿主文件(地址)
                    try:
                        值=上下文.workspaceFiles.读取字节(工作区文件作用域(上下文,文件['sessionId']),相对路径,{'baseFile':文件['path']},None)
                    except Exception as 错误:
                        if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                            return {'ok':False,'error':{'code':错误.code,'message':错误.message}}
                        return {'ok':False,'error':{'message':str(错误)}}
                    return {'ok':True,'value':值}
                return {'配置表单':上下文.configForms,'readRelated':关联读取}

            return 上下文.slots.register({
                'name':'sidebar.right.tab.document',
                'key':超文本体标识,
                'inject':注入,
            },超文本面板)

        return 上下文.slots.inject('sidebar.right.tab.document',登记正文)#等洞

    上下文.副作用(挂正文)#寿命
