'主文档键盘适配器。局部控件在窗口冒泡前仲裁'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy import re
lazy from ...工具.线程调度 import 线程调度器#捕获后等冒泡的零延迟，进程内唯一实现
lazy from ..ui_基础界面组件 import 模态选择器#对话框与菜单
lazy from ..ui_基础界面组件 import 合成观察
if 仅类型检查:
    from .注册表 import 快捷键注册表

__all__=['探测环境','安装键盘']

def 探测环境(文档:object,导航:object)->dict:
    '检测访问设备，而不是服务器操作系统'
    根元素=文档.documentElement
    桌面标记=根元素.getAttribute('data-platform')#没有这个属性时是 None
    if 桌面标记 is None:#缺席才改用导航平台
        if isinstance(导航,dict):#导航对象被桥按结构展开成了字典
            设备=导航.get('platform')
        else:
            设备=导航.platform
    else:#预加载写了标记，空串也算
        设备=桌面标记
    if not isinstance(设备,str):
        设备=''
    if re.search(r'darwin|mac|iphone|ipad',设备,re.IGNORECASE) is not None:
        平台='macos'
    elif re.search(r'win',设备,re.IGNORECASE) is not None:
        平台='windows'
    else:
        平台='linux'
    标签='desktop' if 桌面标记 is not None else 'web'#预加载写过标记就是桌面
    return {'runtime':标签,'platform':平台}

def 安装键盘(窗口:object,快捷键:快捷键注册表,固定:可调用|None=None,原生:bool=False)->可调用:
    '安装输入法组合跟踪，并在局部处理器之后做应用分发'
    文档=窗口.document
    组合=合成观察.观察(文档)
    待定=False#捕获后等冒泡
    取消待定=None
    死键=False#Dead 键残留
    上次模态=None#上一记按键时的最上层模态，用来判断模态有没有换

    def 重置(事件:object=None):
        '使固定序列失效。作为监听时浏览器会传入事件'
        if 固定 is not None:
            固定({'type':'reset'})

    def 失焦(事件:object=None):
        '窗口失焦时清掉死键并重置固定序列'
        nonlocal 死键
        死键=False
        重置()

    def 取消零延迟():
        '撤掉还没跑的零延迟重置'
        nonlocal 取消待定
        if 取消待定 is not None:
            取消待定()
            取消待定=None

    def 捕获(事件:object=None):
        '捕获阶段安排一次零延迟重置'
        nonlocal 待定,取消待定
        if 待定:
            重置()
        取消零延迟()
        待定=True
        def 到期():
            '零延迟后仍没有冒泡键就重置'
            nonlocal 待定,取消待定
            待定=False
            取消待定=None
            重置()
        取消待定=线程调度器.排微任务(到期)#进程内排期，不碰页面定时器

    def 按下(事件:object):
        '冒泡阶段把键交给固定序列，再按需分发可编辑命令'
        nonlocal 待定,死键,上次模态
        取消零延迟()
        待定=False
        目标=None
        for 值 in 事件.composedPath():
            if 值.matches != None:
                目标=值
                break
        元素=目标 if 目标 is not None else 文档.activeElement
        if 元素 is not None and 元素.closest('[data-terminal-screen]'):
            区域='terminal'
        elif 元素 is not None and 元素.closest('input, textarea, select, [contenteditable="true"], [contenteditable=""]'):
            区域='editable'
        else:
            区域='page'
        #局部处理器在这一记之前可能刚开关过模态，所以现查一次。按键是人的速度，查询远比缓存的失效窗口可靠
        对话框表=文档.querySelectorAll(模态选择器)
        长度=对话框表.length
        顶=None if 长度==0 else 对话框表[长度-1]
        if 顶 != 上次模态:
            上次模态=顶
            重置()
        if 顶 == None:
            模态=None
        else:
            声明=顶.getAttribute('data-shortcut-modal')
            模态='other' if 声明 == None else 声明#未声明归其他
        上下文={'region':区域,'modal':模态,'target':元素}
        守卫=组合['guards'](事件) or 死键 or 事件.getModifierState('AltGraph')
        是死=事件.key=='Dead'
        命令死键=是死 and 快捷键.runtime=='web' and 快捷键.platform=='macos' and 事件.code=='KeyN' and 事件.metaKey and 事件.altKey and not 事件.ctrlKey and not 事件.shiftKey#Option+Command+N
        死键=是死
        手势={
            'code':事件.code,
            'control':事件.ctrlKey,
            'alt':事件.altKey,
            'shift':事件.shiftKey,
            'meta':事件.metaKey,
            'repeat':事件.repeat,
            'composing':守卫 or 是死,
            'defaultPrevented':事件.defaultPrevented,
        }

        def 消费():
            '阻止浏览器默认，并清掉命令死键特例'
            nonlocal 死键
            事件.preventDefault()
            if 命令死键:
                死键=False

        if 固定 is not None:#固定序列在可编辑命令之前
            固定({'type':'keydown','gesture':手势,'context':上下文,'consume':消费})
        if 原生:
            return#DOM 只喂固定序列
        快捷键.dispatch({
            **手势,
            'composing':守卫 or (是死 and not 命令死键),
            'defaultPrevented':事件.defaultPrevented,
        },上下文,消费)

    文档.addEventListener('compositionstart',重置,True)
    文档.addEventListener('compositionend',重置,True)
    文档.addEventListener('focusin',重置,True)
    文档.addEventListener('pointerdown',重置,True)
    窗口.addEventListener('keydown',捕获,True)
    窗口.addEventListener('keydown',按下)
    窗口.addEventListener('blur',失焦)

    def 拆除():
        '释放监听、组合守卫和缓存'
        nonlocal 待定,上次模态
        待定=False
        窗口.clearTimeout(待定时器)
        上次模态=None
        组合['dispose']()
        文档.removeEventListener('compositionstart',重置,True)
        文档.removeEventListener('compositionend',重置,True)
        文档.removeEventListener('focusin',重置,True)
        文档.removeEventListener('pointerdown',重置,True)
        窗口.removeEventListener('keydown',捕获,True)
        窗口.removeEventListener('keydown',按下)
        窗口.removeEventListener('blur',失焦)

    return 拆除
