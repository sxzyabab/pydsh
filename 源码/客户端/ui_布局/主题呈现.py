'把主题快照写到这一页的文档上。只收回自己写过的属性和那一个 theme-color'
from __future__ import annotations
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import meta
lazy from .异常 import 布局错误
if 仅类型检查:
    from ..样式工具 import 页面会话

__all__=['深色属性','主题源属性','主题呈现器']

深色属性='data-ds-dark-theme'#深色调色板挂在 body 上
主题源属性='data-ds-theme-source'#light、dark 或 system，宿主据此镜像原生外观
字号变量=frozendict({
    'text':'--dsh-content-font-size',
    'code':'--dsh-code-font-size',
    'terminal':'--dsh-terminal-font-size',
})#三个角色的字号变量
字体变量=frozendict({
    'text':'--dsh-font-family-text',
    'code':'--dsh-font-family-code',
    'terminal':'--dsh-font-family-terminal',
})#三个角色的字体列表。空字符串表示用内置栈


class 主题呈现器:
    '把主题快照写到文档上。body 的内联样式只有这一份，整条重写'
    def __init__(自身,页面会话:页面会话):
        'theme-color 等第一份快照再挂进 head'
        if 页面会话 is None:#没有页面就摸不到文档
            raise 布局错误('主题呈现没有页面')
        自身.页面会话=页面会话
        自身.主题色=None#还没写过 theme-color

    def 施加(自身,快照:dict):
        '写色板、字号、字体与令牌，再用算出的底色更新 theme-color'
        方案=快照['active']['colorScheme']
        根=自身.页面会话.页面根节点()
        根.style.setProperty('color-scheme',方案)#根由宿主拥有，只动这一个属性
        源='system' if 快照['preference']=='system' else 方案
        根.setAttribute(主题源属性,源)
        体=自身.页面会话.页面主体节点()
        if 方案=='dark':
            体.setAttribute(深色属性,'')
        else:
            体.removeAttribute(深色属性)
        片段=[]
        字号表=快照['fontSizes']
        for 角色,变量名 in 字号变量.items():
            片段.append(变量名+':'+str(字号表[角色])+'px')
        字体表=快照['fontFamilies']
        for 角色,变量名 in 字体变量.items():
            列表=字体表[角色]
            if 列表!='':#空字符串表示内置栈，不列这一项就是删掉旧值
                片段.append(变量名+':'+列表)
        for 名,值 in 快照['active']['tokens'].items():
            片段.append(名+':'+str(值))
        体.setAttribute('style',';'.join(片段))
        自身.刷新主题色(体)

    def 刷新主题色(自身,主体:object):
        'theme-color 跟着算出的底色走。第一次用到时才建这个 meta'
        if 自身.主题色 is None:
            自身.主题色=自身.页面会话.创建元素(meta({'name':'theme-color'}))
        自身.主题色.setAttribute('content',自身.页面会话.读样式值(主体,'background-color'))
        if not 自身.主题色.isConnected:
            自身.页面会话.挂到页面头(自身.主题色)#meta 不是样式，走 head 直挂

    def 拆除(自身):
        '收回色板、字号、字体、令牌和自有的 theme-color'
        if 自身.主题色 is None:#还没写过文档
            return
        根=自身.页面会话.页面根节点()
        根.style.removeProperty('color-scheme')
        根.removeAttribute(主题源属性)
        体=自身.页面会话.页面主体节点()
        体.removeAttribute(深色属性)
        体.setAttribute('style','')#内联样式只有这一份，整份清掉就是收回字号、字体与令牌
        自身.主题色.remove()
        自身.主题色=None
