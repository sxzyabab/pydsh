'Desktop 手势使用实时焦点、模态状态和已验证的嵌入所有权'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from ..ui_基础界面组件 import 模态选择器#对话框与菜单

if 仅类型检查:
    from .注册表 import 快捷键注册表

__all__=['安装原生键盘']

可编辑选择='input, textarea, select, [contenteditable="true"], [contenteditable=""]'
侧栏网页视图='webview[data-sidebar-browser-frame]'
侧栏框架='iframe[data-sidebar-browser-frame], iframe[data-html-preview]'

def 安装原生键盘(窗口:object,键盘:object,注册表:快捷键注册表,取快照:可调用,重置:可调用|None=None)->object:
    '把原生菜单、主 frame 和嵌入 frame 的输入接到共享命令注册表'
    文档=窗口.document

    def 是内嵌框架(节点:object)->bool:
        '是否 iframe。标签名是能从页面读回的字符串'
        if 节点 == None:#桥上缺节点时是 undefined，不是 None
            return False
        标签=节点.tagName
        if 标签 == None:
            return False
        return str(标签).upper()=='IFRAME'

    def 手势自(输入:dict)->dict:
        '从已验证输入取出分发用手势'
        手势={
            'code':输入['code'],
            'control':输入['control'],
            'alt':输入['alt'],
            'shift':输入['shift'],
            'meta':输入['meta'],
            'repeat':输入['repeat'],
            'composing':False,
            'defaultPrevented':False,
        }
        if 输入.get('secondCode') != None:
            手势['secondCode']=输入['secondCode']
        return 手势

    def 空消费():
        '原生侧已经消费，这里不再阻止默认'
        return None

    def 处理(输入:dict):
        '一条已验证的原生输入'
        if 输入['revision']!=取快照()['revision']:
            return
        if 重置 is not None:
            重置()
        目标=文档.activeElement
        #沿 shadow 找到真正焦点，停在侧栏 webview
        while 目标 != None:
            影=目标.shadowRoot
            if 影 == None:
                break
            内焦=影.activeElement
            if 内焦 == None:
                break
            if 目标.matches(侧栏网页视图):
                break
            目标=内焦
        对话框=文档.querySelectorAll(模态选择器)
        长度=对话框.length
        顶=None if 长度==0 else 对话框[长度-1]
        if 目标 != None and 目标.closest('[data-terminal-screen]'):
            区域='terminal'
        elif 目标 != None and 目标.matches(可编辑选择):
            区域='editable'
        else:
            区域='page'
        if 顶 is None:
            模态=None
        else:
            声明=顶.getAttribute('data-shortcut-modal')
            模态='other' if 声明 == None else 声明#未声明归其他
        上下文={'target':目标,'region':区域,'modal':模态}
        种类=输入['kind']
        #菜单、主 frame、webview、iframe：身份对不上就丢掉
        if 种类=='menu':
            注册表.invoke(输入['commandId'],上下文)
            return
        if 种类=='keyboard':
            注册表.dispatch(手势自(输入),上下文,空消费)
            return
        if 种类=='webview':
            if 目标 == None:
                return
            if 目标.matches(侧栏网页视图) is not True or not 目标.isConnected:
                return
            if 输入['frameName']=='' or 目标.getAttribute('name')!=输入['frameName']:
                return
            注册表.dispatch(手势自(输入),{**上下文,'source':'webview'},空消费)
            return
        if not 是内嵌框架(目标) or not 目标.isConnected:
            return
        if not 目标.matches(侧栏框架):
            return
        if 输入['frameName']=='' or 目标.name!=输入['frameName']:
            return
        注册表.dispatch(手势自(输入),{**上下文,'source':'iframe'},空消费)

    return 键盘.subscribe(处理)#订阅并返回拆除器
