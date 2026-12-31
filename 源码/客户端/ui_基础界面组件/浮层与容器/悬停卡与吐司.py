'锚旁的悬停卡与吐司。两者都由父级决定出现与否，根跟着父级的描述树重建'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.js import JavaScript对象 as 页面节点
lazy from pywebbridge.元素 import button,div,span,text,元素
lazy from ..组件 import 组件
lazy from ..icons import 描边图标集
lazy from ...样式工具 import 剪贴板工具
lazy from ....工具.线程调度 import 线程调度器#吐司的保持时长走进程内定时堆
lazy from .浮层 import 摆位规格
lazy from ..样式_悬停卡 import 样式模块,所有样式
lazy from ..样式_吐司 import 样式模块 as 吐司样式模块,所有样式 as 吐司样式表

__all__=[
    '悬停卡','悬停卡规格','悬停卡动作',
    '吐司','吐司动作','吐司规格',
    '保持毫秒','所有样式','吐司样式表',
]


@数据类(frozen=True)
class 悬停卡动作:
    '复制钮的三种文案。文本缺席就没有复制钮'
    文本:str|None
    复制前:str
    复制后:str


@数据类(frozen=True)
class 悬停卡规格:
    '一轮悬停卡的只读形状。渲染只读这里，不再碰份额'
    内容:tuple
    附加类:str
    可见:bool
    动作:悬停卡动作
    锚名:str|None=None

    @classmethod
    def 从份额(类,份额:dict)->悬停卡规格:
        '''外部协议只在这里读一次。
        属性不是 dict 时抛 TypeError。
        content 缺席或为 None 时内容为空元组。
        className 缺席或为 None 时再看 class，都没有就是空串。
        open 只有 True 才算打开，缺席就是收起。
        copyText 缺席或为 None 时没有复制文本。
        copyLabel 缺席或为 None 时是「复制」。
        copiedLabel 缺席或为 None 时是「复制成功」。
        页面与其余键忽略。
        '''
        if type(份额) is not dict:
            raise TypeError('悬停卡份额必须是 dict')
        附加类=份额.get('className')
        if 附加类 is None:
            附加类=份额.get('class')
        文本=份额.get('copyText')
        复制前=份额.get('copyLabel')
        复制后=份额.get('copiedLabel')
        return 类(
            内容=子节点收拢器.收子(份额.get('content')),
            附加类='' if 附加类 is None else str(附加类),
            可见=份额.get('open') is True,
            动作=悬停卡动作(
                文本=文本,
                复制前='复制' if 复制前 is None else str(复制前),
                复制后='复制成功' if 复制后 is None else str(复制后),
            ),
            锚名=份额.get('锚名'),
        )

    def 根类名(自身)->str:
        '基础类加调用方给的附加类'
        if 自身.附加类=='':
            return '悬停卡'
        return '悬停卡 '+自身.附加类


class 子节点收拢器:
    '字符串、元素描述、页面节点收成描述元组'
    @classmethod
    def 收子(类,内容:object)->tuple:
        '列表摊平'
        if 内容 is None:
            return ()
        种类=type(内容)
        if 种类 is str:
            return (text(内容),)
        if 种类 is list or 种类 is tuple:
            动态=[]
            for 项 in 内容:
                for 块 in 类.收子(项):
                    动态.append(块)
            return tuple(动态)
        #类型链认出描述和页面节点。页面句柄不能做实例检查
        当前类=种类
        while 当前类 is not None:
            if 当前类 is 元素 or 当前类 is 页面节点:
                return (内容,)
            当前类=当前类.__base__
        raise TypeError('悬停卡内容必须是字符串、元素描述、页面节点或列表')


class 悬停卡(组件):
    '锚旁弹出的卡片。出现与否由父级声明，卡片留在父级的描述树里'
    __样式表__=所有样式

    def __init__(自身,属性:dict):
        '本地状态只有复制反馈'
        super().__init__(属性)
        自身.已复制=False

    def 渲染(自身)->元素:
        '卡片本体。复制文本存在时再接一颗复制钮；出现与否只看份额的打开'
        规格=悬停卡规格.从份额(自身.属性)
        子=list(规格.内容)
        if 规格.动作.文本 is not None:
            子.append(button({
                'type':'button',
                '被点击时':自身.点击_复制按钮,
            },自身.复制文字(规格)))
        样式=None if 规格.锚名 is None else 摆位规格().定位样式(规格.锚名)
        return div({
            'class':规格.根类名(),
            'data-dsh-css':样式模块,
            'hidden':规格.可见 is not True,
        },*子,样式=样式)

    def 复制文字(自身,规格:悬停卡规格)->str:
        '已复制后换成功文案'
        if 自身.已复制:
            return 规格.动作.复制后
        return 规格.动作.复制前

    def 点击_复制按钮(自身,_事件:页面节点|None=None):
        '写入剪贴板后换成成功文案。写不进就保持原按钮'
        规格=悬停卡规格.从份额(自身.属性)
        if 规格.动作.文本 is None or 自身.已复制:
            return
        if 剪贴板工具.写剪贴板(str(规格.动作.文本)) is False:
            return
        自身.已复制=True
        自身.刷新()


保持毫秒=3000


@数据类(frozen=True)
class 吐司动作:
    '一条可点的尾巴。前缀缺席就是没有，标签缺席是空串，回调缺席就不响应'
    前缀:str|None=None
    标签:str=''
    回调:可调用|None=None


@数据类(frozen=True)
class 吐司规格:
    '一轮吐司的只读形状。渲染只读这里，不再碰份额'
    保持:int
    文字:str
    语气:str|None
    图标:object
    动作列:tuple
    完成:可调用|None=None

    @classmethod
    def 从份额(类,份额:dict)->吐司规格:
        '''外部协议只在这里读一次。
        属性不是 dict 时抛 TypeError。
        holdMs 缺席或为 None 时用保持毫秒，否则原样留下。
        text 缺席或为 None 时是空串，否则转成字符串。
        tone、icon 缺席或为 None 时记为没有。
        actions 缺席或为 None 时是空元组；不是 list 或 tuple 就抛 TypeError。
        每一项必须是 dict，否则抛 TypeError。
        prefix 缺席或为 None 时没有前缀，否则转成字符串。
        label 缺席或为 None 时是空串，否则转成字符串。
        onClick 缺席或为 None 时没有回调。
        页面、window 与其余键忽略。
        '''
        if type(份额) is not dict:
            raise TypeError('吐司份额必须是 dict')
        保持=份额.get('holdMs')
        文字=份额.get('text')
        原始列=份额.get('actions')
        if 原始列 is None:
            原始列=()
        if type(原始列) not in (list,tuple):
            raise TypeError('吐司的 actions 必须是 list 或 tuple')
        动作列=[]
        for 动作 in 原始列:
            if type(动作) is not dict:
                raise TypeError('吐司的每一条动作必须是 dict')
            前缀=动作.get('prefix')
            标签=动作.get('label')
            动作列.append(吐司动作(
                前缀=None if 前缀 is None else str(前缀),
                标签='' if 标签 is None else str(标签),
                回调=动作.get('onClick'),
            ))
        return 类(
            保持=保持毫秒 if 保持 is None else 保持,
            文字='' if 文字 is None else str(文字),
            语气=份额.get('tone'),
            图标=份额.get('icon'),
            动作列=tuple(动作列),
            完成=份额.get('onDone'),
        )


class 吐司(组件):
    '滑入、保持、淡出。成功语气自带勾圈，保持时长写进样式变量'
    __样式表__=吐司样式表

    def __init__(自身,属性:dict):
        '保持时长从实例建好那一刻算起。渲染路径不排表，保持纯函数'
        super().__init__(属性)
        自身.完成定时=None
        规格=吐司规格.从份额(属性)
        if 规格.完成 is not None:
            自身.完成定时=线程调度器.排期(规格.保持,自身.到点)

    def 渲染(自身)->元素:
        '图标、正文和动作。整棵描述每轮重建，不复用节点'
        规格=吐司规格.从份额(自身.属性)
        子节点=[]
        #模块样式把 .icon 和标记写在同一个元素上，成功色靠 success
        if 规格.语气=='success':
            子节点.append(span({
                'class':'icon success',
                'data-dsh-css':吐司样式模块,
                'aria-hidden':'true',
            },描边图标集.勾圈({'size':16})))
        elif 规格.图标 is not None:
            子节点.append(span({
                'class':'icon',
                'data-dsh-css':吐司样式模块,
                'aria-hidden':'true',
            },规格.图标))
        #每条动作现造点击，接在正文后面
        文字子=[规格.文字]
        for 动作 in 规格.动作列:
            if 动作.前缀 is not None:
                文字子.append(span({},动作.前缀))

            def 点击_动作项(_事件:页面节点|None=None,回调:可调用|None=动作.回调):
                '把这一条动作交给业主。没有回调就什么都不做'
                if 回调 is not None:
                    回调()
            文字子.append(button({
                'type':'button',
                'class':'action',
                'data-dsh-css':吐司样式模块,
                '被点击时':点击_动作项,
            },动作.标签))
        子节点.append(span({
            'class':'text',
            'data-dsh-css':吐司样式模块,
        },*文字子))
        return div({
            'class':'toast',
            'data-dsh-css':吐司样式模块,
            'role':'alert',
        },*子节点,样式={'--dsh-toast-hold':str(规格.保持)+'ms'})

    def 到点(自身):
        '保持时长走完。先清定时再交回调，回调里重画不会重排'
        自身.完成定时=None
        规格=吐司规格.从份额(自身.属性)
        if 规格.完成 is None:
            return
        规格.完成()

    def 拆除(自身):
        '停掉保持定时，再交基类'
        if 自身.完成定时 is not None:
            自身.完成定时()
            自身.完成定时=None
        super().拆除()
