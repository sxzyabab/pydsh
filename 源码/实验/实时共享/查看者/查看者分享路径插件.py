'查看页认下工作区文件地址，并说明这一页打不开文件内容'
from __future__ import annotations
from typing import TYPE_CHECKING as 仅类型检查
from urllib.parse import unquote
from pywebbridge.元素 import p,text
from ....客户端.ui_基础界面组件 import 组件
from ....客户端.ui_侧边栏_右侧 import 页签变了
from ..分享选项 import 获取文案
from .样式_查看者分享路径 import 样式模块,所有样式
if 仅类型检查:
    from ....依赖.cordis import 上下文

__all__=['查看者分享路径插件','基名','分享路径定义','查看者分享路径正文']

分享路径标识='@deepseek-ai/dsh-experimental-liveshare/viewer-share-path'
分享路径种类='liveshare-share-path'


def 基名(地址:object)->str:
    'file 地址的最后一段。百分号坏了就原样显示'
    if not isinstance(地址,str) or 地址=='':
        return ''
    末段=地址[地址.rfind('/')+1:]
    if 末段=='':
        return 地址
    try:
        return unquote(末段)
    except Exception:
        return 末段


def 分享路径定义()->dict:
    'builtin 档认下 dsh-resource://file/**'
    return {
        'id':分享路径标识,
        'kind':分享路径种类,
        'patterns':['dsh-resource://file/**'],
        'priority':'builtin',
        'title':基名,
    }


def 页签内容标识(属性:dict)->str:
    '页签上的文件地址'
    信息=属性['页签'].读()
    if isinstance(信息,dict):
        页签=信息.get('tab')
    else:
        页签=getattr(信息,'tab',None)
    if isinstance(页签,dict):
        return 页签.get('contentId') or ''
    if 页签 is None:
        return ''
    return getattr(页签,'contentId','') or ''


class 查看者分享路径插件:
    '认下工作区文件地址，并在页签里回答'
    依赖=['slots','sidebarRightTabs']

    def __init__(自身,上下文:上下文,配置值:object=None):
        '记下上下文与原始配置'
        自身.上下文=上下文
        自身.配置值=配置值

    def 初始化(自身):
        上下文=自身.上下文
        def 登记类型()->object:
            '注册这一页自己的页签种类'
            return 上下文.sidebarRightTabs.register(分享路径定义())

        def 登记槽()->object:
            '正文挂在右侧页签槽'
            return 上下文.slots.register({
                'name':'sidebar.right.pane.tab',
                'key':分享路径标识,
            },查看者分享路径正文)

        def 登记体()->object:
            '插进页签槽'
            return 上下文.slots.inject('sidebar.right.pane.tab',登记槽)

        上下文.副作用(登记类型)
        上下文.副作用(登记体)

default=查看者分享路径插件


class 查看者分享路径正文(组件):
    '说明这一页不能显示读者点开的文件'
    __样式表__=所有样式
    必需份额=('页签',)
    __监听事件__=(页签变了,)

    def 渲染(自身)->object:
        '一句说明，文件地址写在自己的标记上'
        return p({
            'class':'unavailable','data-dsh-css':样式模块,
            'data-liveshare-share-path':页签内容标识(自身.属性),
        },text(获取文案(自身.属性.get('t'),'viewer.sharePath.unavailable')))
