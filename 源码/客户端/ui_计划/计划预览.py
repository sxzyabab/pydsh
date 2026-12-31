'侧栏里的计划正文与侧栏标签上的计划标题。两者读同一份导航与资源'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,p,section,span,text
lazy from ..ui_基础界面组件 import 组件
lazy from ..ui_基础界面组件 import 材料图标
lazy from ..ui_基础界面组件 import 样式_Markdown文本#正文的样式表
lazy from ..ui_基础界面组件 import 定稿渲染器#整篇一次渲染
lazy from ..ui_基础界面组件 import 视图描述器#结构树摊成元素描述
lazy from ..ui_侧边栏_右侧 import 页签变了
lazy from .计划 import 计划文档
lazy from .审阅预览 import 审阅预览地址
lazy from .样式_计划预览 import 样式模块,所有样式

__all__=['计划正文','计划标签标题','样式模块','所有样式']

资源变了='resources/changed'#资源地址存储广播
正文代码标签={'copyLabel':'复制','copiedLabel':'复制成功'}#跨边界：这两句交给 Markdown 组件的份额，键名随它的协议


@数据类(frozen=True)
class 计划失败:
    '资源协议交回的一次读取失败。码是协议键，消息是承载方的诊断'
    码:str|None
    消息:str

    @classmethod
    def 从原始(类,失败:object)->计划失败:
        '失败帧可以是字符串。那时只有说明，没有协议码'
        if isinstance(失败,str):
            return 类(None,失败)
        return 类(失败.get('code'),str(失败.get('message') or ''))

    def 说明文(自身)->str:
        '预览里给用户看的一句。本包自己的失败码换成本包文案，其余保留承载方诊断'
        if 自身.码=='plan/invalid-address':
            return '计划地址无效'
        if 自身.码=='plan/unavailable':
            return '无法读取会话历史'
        if 自身.码=='plan/not-found':
            return '未找到这份计划'
        if 自身.码=='plan/read-failed':
            return '会话历史在这份计划之前就结束了'
        return 自身.消息


@数据类(frozen=True)
class 资源读数:
    '一份资源快照的读取面。状态与失败是资源协议字段，正文另由 计划文档 承载'
    状态:str
    失败:计划失败|None

    @classmethod
    def 从原始(类,资源:dict)->资源读数:
        '资源快照是资源协议载荷，键名照协议读一次'
        失败=None
        if 资源.get('failure') is not None:
            失败=计划失败.从原始(资源['failure'])
        return 类(str(资源.get('status')),失败)


@数据类(frozen=True)
class 预览读取:
    '侧栏这一轮要读的标签、资源状态与正文'
    标签:dict
    是否临时:bool
    资源:资源读数
    文档:计划文档|None

    @classmethod
    def 从属性(类,属性:dict)->预览读取:
        '''临时审阅读导航里带的参数，已记录计划读资源当前值。

        资源流由侧栏那张签钉住（标签域按签的寿命调 resources.钉住），
        这两处组件只读快照，不另持一份。'''
        标签=属性['页签'].读()['tab']
        导航=标签['navigation']
        地址=导航['address']
        资源=属性['资源'].取记录(地址).存储.读快照()
        是否临时=审阅预览地址.是否临时(地址)
        if 是否临时:
            参数=导航.get('params')
            正文源=参数.get('planReview') if isinstance(参数,dict) else None
        else:
            正文源=资源.get('value')
        if isinstance(正文源,dict):
            文档=计划文档.从原始(正文源)
        else:
            文档=None
        return 类(标签,是否临时,资源读数.从原始(资源),文档)


class 状态块(div):
    '一行状态句，资源失败时再加一条原因'
    def __init__(自身,资源:资源读数,是否临时:bool):
        '临时预览过期只说失效，不再重复资源里的失败'
        if 是否临时:
            状态句='临时计划预览已失效，请从仍在等待审批的卡片重新打开。'
        elif 资源.状态=='none':
            状态句='计划预览不可用'
        elif 资源.状态=='failed':
            状态句='无法读取计划'
        else:
            状态句='正在读取计划…'
        子=[状态句]
        失败=None if 是否临时 else 资源.失败
        if 失败 is not None:
            子.append(p({},失败.说明文()))
        super().__init__({
            'class':'message','data-dsh-css':样式模块,'role':'status',
        },*子)


class 文档节(section):
    '正文外面套两层容器。整篇一次渲染，块描述直接摊进文档节里'
    def __init__(自身,文档:计划文档):
        super().__init__({'class':'preview','data-dsh-css':样式模块,
            'aria-label':文档.标题},
            div({'class':'document','data-dsh-css':样式模块},
                div({'class':'markdown','data-dsh-css':样式_Markdown文本.样式模块},
                    *视图描述器.描述视图(定稿渲染器.定稿渲染(文档.正文,正文代码标签)))))


class 计划正文(组件):
    '侧栏里这份计划的只读 Markdown 正文'
    必需份额=('页签','资源')
    __样式表__=(*所有样式,*样式_Markdown文本.所有样式)
    __监听事件__=(资源变了,页签变了)#资源到了或页签换了就换自己这一棵

    def 渲染(自身)->object:
        '没有正文时显示读取状态，有正文就把整篇 Markdown 摊进两层容器'
        读取=预览读取.从属性(自身.属性)
        if 读取.文档 is None:
            return 状态块(读取.资源,读取.是否临时)
        return 文档节(读取.文档)


class 计划标签标题(组件):
    '侧栏标签上的计划文件图标与标题'
    必需份额=('页签','资源')
    __样式表__=所有样式
    __监听事件__=(资源变了,页签变了)#标题要从兜底字换成计划名

    def 渲染(自身)->object:
        '图标后面跟标题。计划还没读到时用标签上原来的字'
        读取=预览读取.从属性(自身.属性)
        if 读取.文档 is None:
            标题=读取.标签['title']
        else:
            标题=读取.文档.标题 or 读取.标签['title']
        #draft 是 Material 图标里表示通用文档的字形名。titleIcon 只占位不收缩
        图标=材料图标('draft',16,'titleIcon',样式模块)
        return span({'style':'display:contents'},图标,text(str(标题)))
