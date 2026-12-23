'浏览器半：把 text 登记成右侧侧栏标签类型'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from .配置 import 配置
from ...工具.工作区路径 import 解析文件地址
from .状态.定义 import 文本预览种类,文本预览标识,基名
from .状态.存储 import 文本存储
from .面板.面 import 文本面
from .服务.远程过程调用 import 创建分页读,文档文件字节,工作区文件作用域
from .文档.注册表 import 文档预览注册表
from .文本与代码.纯文本登记 import 登记 as 登记纯文本
from .标记文本 import 登记 as 登记标记文本
from .html import 登记 as 登记超文本
from .媒体与缩放.图像登记 import 登记 as 登记图像
from .pdf import 登记 as 登记pdf
from .文本与代码.代码登记 import 登记 as 登记代码
from .office import 登记 as 登记Office
from .excel import 登记 as 登记表格
from . import (
    状态,
    面板,
    服务,
    文本预览,
    文本与代码,
    媒体与缩放,
    文档,
    标记文本,
    html,
    pdf,
    office,
    excel,
)
from .文本预览.文本预览 import 文本预览
from .文本预览.文本标题 import 文本标题
if 仅类型检查:
    from ...依赖.cordis import 上下文

__all__=[
    '侧边栏文档预览界面插件',
    '状态','面板','服务','文本预览','文本与代码',
    '媒体与缩放','文档','标记文本','html','pdf','office','excel',
]


class 侧边栏文档预览界面插件:
    '登记类型、正文与标签页标题，并挂各格式渲染器。上限用本插件配置'
    依赖=['slots','sidebarRightTabs','workspaceFiles','sessions','sessionPersistence','sandboxPolicy','configForms','resources']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        #进来的配置先收成缓存上限，注册表跟插件一起拆
        上下文=自身.上下文
        配置值=自身.配置值
        if 配置值 is None:
            配置值={}
        上限=配置(配置值)
        预览表=文档预览注册表(上下文)
        def 提供注册表()->object:
            '交出 documentPreviews。返回值是拆除器'
            return 上下文.反射.提供服务('documentPreviews',预览表)
        上下文.副作用(提供注册表)

        #text 类型只登记一次，不带会话的地址拒绝打开
        def 标题名(地址:str)->str:
            '标签页标题用解码后的文件名'
            return 基名(地址)
        def 能否打开(地址:str)->bool:
            '只认带会话的文件地址'
            解析=解析文件地址(地址)
            return isinstance(解析,dict) and 解析.get('scope')=='session'
        def 登记类型()->object:
            '登记 text 类型。优先级是回落'
            return 上下文.sidebarRightTabs.register({
                'id':文本预览标识,
                'kind':文本预览种类,
                'patterns':['dsh-resource://file/[\\s\\S]+'],
                'priority':'fallback',
                'canOpen':能否打开,
                'title':标题名,
            })
        上下文.副作用(登记类型,'ui-sidebar-documentpreview: text type')

        #会话拆掉时表里不能留下这一份预览状态
        文本存储表={}
        def 取(会话标识:object)->文本存储:
            '这一会话的预览状态，第一次用时才建'
            if 会话标识 not in 文本存储表:
                文本存储表[会话标识]=文本存储(上下文)
            return 文本存储表[会话标识]
        def 忘掉(会话标识:object):
            '丢掉这一会话的预览状态'
            文本存储表.pop(会话标识,None)
        def 会话拆除(派发对象:object,会话:object):
            忘掉(会话.id)
        上下文.监听('session/disposed',会话拆除)

        #整文件读接在工作区上，文本面同时用它和分页读
        def 完整读(文件:dict)->dict:
            '完整字节读。成功时把 data 解成字节'
            try:
                值=上下文.workspaceFiles.读取字节(工作区文件作用域(上下文,文件['sessionId']),文件['path'],{},None)
            except Exception as 错误:
                if 'code' in 错误.__dict__ and 'message' in 错误.__dict__:
                    return {'ok':False,'error':{'code':错误.code,'message':错误.message}}
                return {'ok':False,'error':{'message':str(错误)}}
            return {'ok':True,'value':文档文件字节(值)}
        面=文本面(创建分页读(上下文),完整读,上下文.resources)

        #正文槽和标题槽分两次注入
        def 挂正文()->object:
            '正文进带键席位'
            def 登记正文()->object:
                '登记文本预览'
                def 注入面(会话标识:object,动作:object,*位置参数:object)->dict:
                    '业务面加上预览登记表、文本存储与资源服务'
                    实例=取(会话标识)
                    基=面(会话标识,实例)
                    基['预览表']=预览表
                    基['存储']=实例
                    基['资源']=上下文.resources
                    return 基
                return 上下文.slots.register({
                    'name':'sidebar.right.pane.tab',
                    'key':文本预览标识,
                    'children':{
                        'sidebar.right.tab.document':{
                            'kind':'keyed',
                            'scope':'session',
                            'inject':{'资源':上下文.resources},
                        },
                        'sidebar.right.tab.document.actions':{'kind':'list','scope':'session'},
                        'sidebar.right.tab.document.unpreviewable':{'kind':'list','scope':'session'},
                        'sidebar.right.tab.document.action':{
                            'kind':'keyed',
                            'scope':'session',
                        },
                    },
                    'inject':注入面,
                },文本预览)
            return 上下文.slots.inject('sidebar.right.pane.tab',登记正文)
        上下文.副作用(挂正文,'ui-sidebar-documentpreview: text body')
        def 挂标题()->object:
            '标签页标题进带键席位'
            def 登记标题()->object:
                '登记文本标题'
                return 上下文.slots.register({
                    'name':'sidebar.right.pane.tab.title',
                    'key':文本预览标识,
                },文本标题)
            return 上下文.slots.inject('sidebar.right.pane.tab.title',登记标题)
        上下文.副作用(挂标题,'ui-sidebar-documentpreview: text title')

        #槽位接好之后才登记各格式
        登记纯文本(上下文)
        登记标记文本(上下文)
        登记超文本(上下文)
        登记图像(上下文)
        登记pdf(上下文)
        登记代码(上下文)
        登记Office(上下文,上限['office'])
        登记表格(上下文,上限['excel'])

default=侧边栏文档预览界面插件
