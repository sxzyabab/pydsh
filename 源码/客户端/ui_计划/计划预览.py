'侧栏里的计划正文与侧栏标签上的计划标题。两者读同一份导航与资源'
from pywebbridge.元素 import div,p,section,span,text
from ..ui_基础界面组件 import 组件
from ..ui_基础界面组件 import 材料图标
from ..ui_基础界面组件 import 样式_Markdown文本#正文的样式表
from ..ui_基础界面组件 import 定稿渲染#整篇一次渲染
from ..ui_基础界面组件 import 描述视图#结构树摊成元素描述
from ..ui_侧边栏_右侧 import 页签变了
from .审阅预览 import 是否审阅预览地址
from .样式_计划预览 import 样式模块,所有样式

__all__=['计划正文','计划标签标题','样式模块','所有样式']

资源变了='resources/changed'#资源地址存储广播
正文代码标签={'copyLabel':'复制','copiedLabel':'复制成功'}#跨边界：这两句交给 Markdown 组件的份额，键名随它的协议


def 读计划(属性):
    '''临时审阅读导航里带的参数，已记录计划读资源当前值。

    资源流由侧栏那张签钉住（标签域按签的寿命调 resources.钉住），
    这两处组件只读快照，不另持一份。'''
    标签=属性['页签'].读()['tab']
    导航=标签['navigation']
    地址=导航['address']
    资源=属性['资源'].取记录(地址).存储.读快照()
    是否临时=是否审阅预览地址(地址)
    if 是否临时:
        参数=导航.get('params')
        正文源=参数.get('planReview') if isinstance(参数,dict) else None
    else:
        正文源=资源.get('value') if isinstance(资源,dict) else None
    return 标签,资源,是否临时,正文源


def 读取状态句(资源,是否临时):
    '还没有正文时显示哪一句'
    if 是否临时:
        return '临时计划预览已失效，请从仍在等待审批的卡片重新打开。'
    if isinstance(资源,dict):
        状态=资源.get('status')
        if 状态=='none':
            return '计划预览不可用'
        if 状态=='failed':
            return '无法读取计划'
    return '正在读取计划…'


def 失败句(失败):
    '资源失败按码换成中文，认不出的码就用消息原文'
    if isinstance(失败,str):
        return 失败
    代码=失败.get('code')
    if 代码=='plan/invalid-address':
        return '计划地址无效'
    if 代码=='plan/unavailable':
        return '无法读取会话历史'
    if 代码=='plan/not-found':
        return '未找到这份计划'
    if 代码=='plan/read-failed':
        return '会话历史在这份计划之前就结束了'
    消息=失败.get('message')
    return str(消息) if 消息 else ''


class 状态块(div):
    '一行状态句，资源失败时再加一条原因'
    def __init__(自身,资源,是否临时):
        子=[读取状态句(资源,是否临时)]
        失败=资源.get('failure') if isinstance(资源,dict) and not 是否临时 else None
        if 失败 is not None:
            子.append(p({},失败句(失败)))
        super().__init__({'class':'message','data-dsh-css':样式模块,'role':'status'},*子)


class 文档节(section):
    '正文外面套两层容器。整篇一次渲染，块描述直接摊进文档节里'
    def __init__(自身,正文源):
        super().__init__({'class':'preview','data-dsh-css':样式模块,
            'aria-label':str(正文源['title'])},
            div({'class':'document','data-dsh-css':样式模块},
                div({'class':'markdown','data-dsh-css':样式_Markdown文本.样式模块},
                    *描述视图(定稿渲染(正文源['markdown'],正文代码标签)))))


class 计划正文(组件):
    '侧栏里这份计划的只读 Markdown 正文'
    必需份额=('页签','资源')
    __样式表__=(*所有样式,*样式_Markdown文本.所有样式)
    __监听事件__=(资源变了,页签变了)#资源到了或页签换了就换自己这一棵

    def 渲染(自身):
        '没有正文时显示读取状态，有正文就把整篇 Markdown 摊进两层容器'
        _,资源,是否临时,正文源=读计划(自身.属性)
        if 正文源 is None:
            return 状态块(资源,是否临时)
        return 文档节(正文源)


class 计划标签标题(组件):
    '侧栏标签上的计划文件图标与标题'
    必需份额=('页签','资源')
    __样式表__=所有样式
    __监听事件__=(资源变了,页签变了)#标题要从兜底字换成计划名

    def 渲染(自身):
        '图标后面跟标题。计划还没读到时用标签上原来的字'
        标签,_,_,正文源=读计划(自身.属性)
        标题=(正文源 or {}).get('title') or 标签['title']
        #draft 是 Material 图标里表示通用文档的字形名。titleIcon 只占位不收缩
        图标=材料图标('draft',16,'titleIcon',样式模块)
        return span({'style':'display:contents'},图标,text(str(标题)))
