'代码块与 Json 块：围栏正文、复制按钮与可折叠 JSON。复制只写剪贴板'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from json import dumps as 编码
lazy from pywebbridge import JavaScript对象
lazy from pywebbridge.元素 import button,code,div,pre,span,元素
lazy from ...组件 import 组件
lazy from ....样式工具 import 剪贴板工具
lazy from ..样式_代码块 import 样式模块,所有样式
lazy from ..样式_json块 import 样式模块 as Json样式模块,所有样式 as 结构化块所有样式

__all__=[#仅中文公开名
    '代码块','代码块规格','代码块视图','所有样式',
    '结构化块','结构化块规格','结构化块视图','最大字节','结构化块所有样式',
]

默认复制文案='复制'


@数据类(frozen=True)
class 代码块规格:
    '一份代码块的只读形状。代码已去掉仅作终止符的尾换行'
    代码:str=''
    语言:str|None=None
    语言类名:str|None=None
    复制文案:str=默认复制文案
    附加类:str|None=None

    @classmethod
    def 从份额(类,属性:dict)->代码块规格:
        '外部份额只在这里归一一次，此后渲染只读字段'
        原文=属性.get('code')
        原文='' if 原文 is None else 原文
        代码=str(原文)
        if 代码.endswith('\n'):#尾换行只作终止符，显示与复制都不带
            代码=代码[:-1]
        原语言=属性.get('lang')
        语言=None
        语言类名=None
        if 原语言 is not None:
            语言=str(原语言)
            if type(原语言) is str and 原语言!='':#只有真语言名才写进类名
                语言类名='language-'+原语言
        原复制=属性.get('copyLabel')
        复制文案=默认复制文案 if 原复制 is None else str(原复制)
        原类=属性.get('class')
        附加类=None
        if type(原类) is str and 原类!='':
            附加类=原类
        return 类(
            代码=代码,
            语言=语言,
            语言类名=语言类名,
            复制文案=复制文案,
            附加类=附加类,
        )

    def 根类名(自身)->str:
        '根类名带上调用方给的附加类'
        if 自身.附加类 is None:
            return '代码块'
        return '代码块 '+自身.附加类


class 代码块视图(div):
    '围栏代码块描述：语言横幅、复制按钮与正文'
    def __init__(自身,规格:代码块规格):
        def 复制(_事件:JavaScript对象|None=None):
            '把显示中的源码写进宿主剪贴板。宿主拒收时什么都不做'
            剪贴板工具.写剪贴板(规格.代码)
        横幅子=[]
        if 规格.语言 is not None:
            横幅子.append(span({
                'class':'代码语言',
                'data-dsh-css':样式模块,
            },规格.语言))
        横幅子.append(button({
            'type':'button',
            'class':'代码复制',
            'data-dsh-css':样式模块,
            '被点击时':复制,
        },规格.复制文案))
        码属性={}
        if 规格.语言类名 is not None:
            码属性['class']=规格.语言类名
        横幅=div({'class':'代码横幅','data-dsh-css':样式模块},*横幅子)
        预=pre({},code(码属性,规格.代码))
        super().__init__({'class':规格.根类名(),'data-dsh-css':样式模块},横幅,预)


class 代码块(组件):
    '语言横幅加围栏正文。整棵描述每轮重建，复制只写剪贴板'
    __样式表__=所有样式

    def 渲染(自身)->元素:
        '这一轮的横幅与正文，整棵描述由规格编出'
        return 代码块视图(代码块规格.从份额(自身.属性))


最大字节=20000#JSON 正文的 UTF-8 字节封顶


@数据类(frozen=True)
class 结构化块规格:
    '一份 JSON 块的只读形状。正文已按字节封顶并带好脚注'
    正文:str=''
    标签:str=''
    默认打开:bool=False

    @staticmethod
    def 默认截断标签(总字节:int)->str:
        '超出封顶时挂在正文末尾的脚注'
        return '… 已截断，共 '+str(总字节)+' 字节'

    @classmethod
    def 从份额(类,属性:dict)->结构化块规格:
        '份额只归一一次：正文在这里序列化并按字节截断，渲染只读字段'
        载荷=属性.get('payload')
        try:
            正文=编码(
                载荷,
                ensure_ascii=False,
                separators=(',',':'),
                allow_nan=False,
                indent=2,
            )
        except (TypeError,ValueError):#载荷不是 JSON 可编码的形状，退回普通文本
            正文=str(载荷)
        字节=正文.encode('utf-8')
        if len(字节)>最大字节:
            原脚=属性.get('truncatedLabel',类.默认截断标签)
            脚=str(原脚(len(字节))) if callable(原脚) else str(原脚)
            切=字节[:最大字节]
            截=''
            while len(切)>0:
                try:
                    截=切.decode('utf-8')
                    break
                except UnicodeDecodeError:#切点落在半个字符上，退一字节再来
                    切=切[:-1]
            正文=截+'\n'+脚
        原标签=属性.get('label')
        标签='' if 原标签 is None else str(原标签)
        原开=属性.get('defaultOpen')
        return 类(正文=正文,标签=标签,默认打开=bool(原开))


class 结构化块视图(div):
    'JSON 块描述：开合按钮，打开时带正文。开合时缺席时按钮不带行为'
    def __init__(自身,规格:结构化块规格,开合时:可调用|None=None,已打开:bool|None=None):
        打开=规格.默认打开 if 已打开 is None else 已打开
        前缀='▾ ' if 打开 else '▸ '
        钮属性={
            'type':'button',
            'class':'toggle',
            'data-dsh-css':Json样式模块,
        }
        if 开合时 is not None:
            钮属性['被点击时']=开合时
        子=[button(钮属性,前缀+规格.标签)]
        if 打开 and 规格.正文!='':
            子.append(pre({
                'class':'body',
                'data-dsh-css':Json样式模块,
            },code({},规格.正文)))
        super().__init__({'class':'root','data-dsh-css':Json样式模块},*子)


class 结构化块(组件):
    '开合是本地的：点一次翻转，然后整棵换自己。正文与脚注每轮从份额归一'
    __样式表__=结构化块所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '份额只记下。开合初值取一次，此后由点击翻'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.已打开=bool(合并.get('defaultOpen'))

    def 点击_切换按钮(自身,_事件:JavaScript对象|None=None):
        '翻转开合并换掉自己'
        自身.已打开=not 自身.已打开
        自身.刷新()

    def 渲染(自身)->元素:
        '开合钮，打开时再接上正文'
        规格=结构化块规格.从份额(自身.属性)
        return 结构化块视图(规格,自身.点击_切换按钮,自身.已打开)
