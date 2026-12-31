'PDF 页占位、加载与失败重试'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div
lazy from ..异常 import pdf工作线程失败
lazy from .存储 import pdf存储变了,pdf存储
lazy from ...ui_侧边栏_右侧 import 页签变了
lazy from .运行时 import 打开pdf
lazy from ..面板.加载指示器 import 加载描述
lazy from ...ui_基础界面组件 import 组件
lazy from .样式_pdf体 import 样式模块,所有样式

__all__=['pdf体','pdf面板','新建pdf面板','失败说明','样式模块','所有样式']


@数据类(frozen=True)
class pdf模型:
    '这一轮 PDF 是失败句还是页占位'
    种类:str
    状态:object=None
    消息:object=None
    重试:object=None
    页数:object=None
    视图:object=None
    打开中:object=None
    加载文:object=None


默认pdf视图={'page':1}


def 失败说明(错误:object)->str:
    '把结构化失败写成中文。说明用错误自己的消息'
    if isinstance(错误,pdf工作线程失败):
        return 'PDF 渲染进程无法继续，请重试'
    if isinstance(错误,Exception) and getattr(错误,'name',None)=='PasswordException':
        return '此 PDF 需要密码，暂不支持预览'
    消息=错误.args[0] if isinstance(错误,Exception) and len(错误.args)>0 else str(错误)
    return f'无法显示 PDF：{消息}'


def pdf体(内容:dict,页签:object,存储:pdf存储,保留标签:可调用)->pdf模型:
    '产出 PDF 读取器结构。本树没有 PDF.js 后端，打开态只给加载文与页占位'
    标签=页签.读()['tab']

    def 取视图(状态:object)->object:
        '本标签的视图，还没有就第一页'
        return 状态.按签.get(标签['id'],默认pdf视图)

    视图=取视图(存储.读快照())
    数据=内容['data'] if 内容.get('kind')=='bytes' else None
    保留标签(标签['id'])
    if 数据 is None:
        return pdf模型(种类='pdf-status',状态='unsupported',消息='PDF 预览需要完整文件内容')

    def 忽略失败(错误:object):
        '打开失败由下面的异常接住'
        return None

    会话=打开pdf(数据,忽略失败)
    try:
        文档=会话['document']()
        页数=文档.numPages if hasattr(文档,'numPages') else 0
        return pdf模型(
            种类='pdf-body',页数=页数,视图=视图,打开中=True,
            加载文='文档渲染中...',重试='重试',
        )
    except Exception as 错:
        会话['dispose']()
        return pdf模型(
            种类='pdf-status',状态='failed',消息=失败说明(错),重试='重试',
        )


def _键齐(属性:dict)->bool:
    '内容、页签和存储都在才画'
    return 'content' in 属性 and '页签' in 属性 and '存储' in 属性


def 新建pdf面板(属性:dict)->object|None:
    '调用点入口：只按属性交回组件实例'
    if not _键齐(属性):
        return None
    return pdf面板(属性)


class pdf面板(组件):
    'PDF 页占位、加载与失败重试'
    __样式表__=所有样式
    必需份额=('页签','存储')
    __监听事件__=(页签变了,pdf存储变了)

    def __init__(自身,属性:dict):
        '只记打开结果与缓存键'
        super().__init__(属性)
        自身.缓存键=None
        自身.模型=None

    def 取模型(自身)->pdf模型:
        '内容变了才重新打开'
        内容=自身.属性['content']
        数据=内容['data'] if 内容.get('kind')=='bytes' else None
        键=id(数据) if 数据 is not None else None
        if 自身.缓存键==键 and 自身.模型 is not None:
            return 自身.模型
        自身.缓存键=键
        取标签=自身.属性['页签']
        存储=自身.属性['存储']
        保留=自身.属性.get('retainTab')
        if 保留 is None:
            def 空保留(*参数:object):
                '无保留钩子时不做事'
                return None

            保留=空保留
        自身.模型=pdf体(内容,取标签,存储,保留)
        return 自身.模型

    def 绑定重试(自身)->可调用:
        '重试清掉缓存再读一次'

        def 重试(事件:object=None):
            '丢掉打开结果'
            自身.缓存键=None
            自身.模型=None
            自身.刷新()

        return 重试

    def 渲染(自身)->object:
        '这一轮的状态句或页占位'
        模型=自身.取模型()
        if 模型.种类=='pdf-status':
            子=[div({},模型.消息)]
            if 模型.状态=='failed':
                子.append(button({
                    'type':'button',
                    'data-pdf-retry':'',
                    '被点击时':自身.绑定重试(),
                },模型.重试))
            return div({'class':'status','data-dsh-css':样式模块},*子)
        子=[]
        if 模型.打开中:
            子.append(加载描述(模型.加载文))
        for 序号 in range(模型.页数):
            子.append(div({'class':'page placeholder','data-dsh-css':样式模块,
                'aria-label':str(序号+1)}))
        return div({'class':'body','data-dsh-css':样式模块},*子)
