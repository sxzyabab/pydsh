'准备界面的画面部件：度量、进度、失败说明、披露行与步骤行'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import dd,div,dt,li,p,progress,small,span
lazy from pywebbridge.元素.SVG import svg
lazy from ...客户端.ui_基础界面组件 import 按钮所有样式
lazy from ...客户端.ui_基础界面组件 import 状态点标记,状态点所有样式
lazy from ...客户端.ui_基础界面组件 import path
lazy from .样式_语音输入 import 样式模块,所有样式 as 语音输入所有样式

__all__=[
    '所有样式','准备文本工具',
    '度量小字','度量读数','识别错误段','估算行','下载进度','准备失败','准备披露','步骤行',
]

所有样式=(*语音输入所有样式,*按钮所有样式,*状态点所有样式)#本包加两颗原语的样式


class 准备文本工具:
    '准备界面读字段、套占位与步骤名'

    @staticmethod
    def 读取字段(对象:object,字段名:str,默认:object=None)->object:
        '字典用键，对象用同名属性'
        if 对象 is None:
            return 默认
        if isinstance(对象,dict):
            return 对象[字段名] if 字段名 in 对象 else 默认
        return getattr(对象,字段名,默认)

    @staticmethod
    def 套入(模板:str,占位表:dict)->str:
        '把花括号占位换成具体文字'
        句=模板
        for 占位名 in 占位表:
            句=句.replace('{'+占位名+'}',str(占位表[占位名]))
        return 句

    @staticmethod
    def 步骤句(种类:object,名称:object)->str:
        '准备步骤的中文名'
        if 种类=='check':
            return '检查本地资源'
        if 种类=='model':
            return '准备语音识别模型'
        if 种类=='vad':
            return '准备语音检测模型'
        if 种类=='verify':
            return '校验模型文件'
        if 种类=='load':
            return 准备文本工具.套入('加载 {name}',{'name':'' if 名称 is None else 名称})
        return '' if 种类 is None else str(种类)


class 度量小字(small):
    '一档灰色的度量小字。下载来源、错误码与下载源助文共用'
    def __init__(自身,文本:str):
        '样式固定在元素里，调用处只给文字'
        super().__init__({'class':'metric','data-dsh-css':样式模块},文本)


class 度量读数(span):
    '会被读屏念出来的度量读数。步骤行与收起行共用'
    def __init__(自身,文本:str):
        'role 是给读屏的，样式与度量小字同源'
        super().__init__({
            'class':'metric',
            'data-dsh-css':样式模块,
            'role':'status',
        },文本)


class 识别错误段(p):
    '一行语音识别失败。保存失败与传输失败共用'
    def __init__(自身,消息:str):
        '句子骨架在元素里，只有消息不同'
        super().__init__({'role':'alert'},准备文本工具.套入(
            '语音识别失败：{message}',{'message':消息}))


class 估算行(div):
    '估算表里的一行'
    def __init__(自身,标题名:str,句子:str):
        '名与值'
        super().__init__({},dt({},标题名),dd({},句子))


class 下载进度(progress):
    '已知总大小时画出进度条。不显示时由调用方决定不挂'
    def __init__(自身,准备状态:object):
        '已完成与总量写成这一轮根的属性'
        已完成=准备状态.已完成字节
        总计=准备状态.总字节
        属性={
            'class':'progress',
            'data-dsh-css':样式模块,
            'aria-label':'下载进度',
        }
        if 已完成 is not None:
            属性['value']=str(已完成)
        if 总计 is not None:
            属性['max']=str(总计)
        super().__init__(属性)


class 准备失败(div):
    '下载失败时写出原因、建议、来源和错误码'
    def __init__(自身,准备状态:object):
        '没有下载分类时只显示准备失败'
        失败=准备状态.下载
        if 失败 is None:
            super().__init__({
                'class':'preparationError',
                'data-dsh-css':样式模块,
                'role':'alert',
            },准备文本工具.套入('准备失败：{message}',{
                'message':准备状态.消息 or '',
            }))
            return
        #有下载分类时写原因、建议、来源，有错误码再补一行
        原因=失败.原因
        子节点=[
            p({
                'class':'preparationError',
                'data-dsh-css':样式模块,
            },自身.下载句(
                原因,
                失败.资源,
                失败.状态码,
            )),
            p({},自身.建议句(原因)),
            度量小字(准备文本工具.套入('下载来源：{source}',{
                'source':失败.来源 or '',
            })),
        ]
        错误码=失败.错误码
        if 错误码:
            子节点.append(度量小字(准备文本工具.套入('错误码：{code}',{'code':错误码})))
        super().__init__({
            'class':'downloadFailure',
            'data-dsh-css':样式模块,
            'role':'alert',
        },*子节点)

    def 下载句(自身,原因:object,资源:object,状态码:object)->str:
        '按失败原因取中文表里的下载句'
        失败占位={
            'resource':'' if 资源 is None else 资源,
            'status':'' if 状态码 is None else 状态码,
        }
        if 原因=='network':
            return 准备文本工具.套入('无法下载 {resource}：连接下载服务失败。',失败占位)
        if 原因=='dns':
            return 准备文本工具.套入('无法下载 {resource}：无法解析下载地址。',失败占位)
        if 原因=='timeout':
            return 准备文本工具.套入('下载 {resource} 超时。',失败占位)
        if 原因=='certificate':
            return 准备文本工具.套入(
                '无法下载 {resource}：安全连接的证书校验失败。',失败占位)
        if 原因=='http':
            return 准备文本工具.套入(
                '无法下载 {resource}：下载服务返回 HTTP {status}。',失败占位)
        if 原因=='integrity':
            return 准备文本工具.套入('{resource} 下载不完整或文件校验失败。',失败占位)
        if 原因=='storage':
            return 准备文本工具.套入(
                '无法保存 {resource}：磁盘空间不足或没有写入权限。',失败占位)
        return 准备文本工具.套入('准备 {resource} 失败。',失败占位)

    def 建议句(自身,原因:object)->str:
        '按失败原因取中文表里的建议'
        if 原因=='network':
            return ('请检查运行 DSH 的机器能否访问下载来源及其模型下载服务；'
                '如需代理，请在该机器上配置后重试。')
        if 原因=='dns':
            return ('请检查运行 DSH 的机器的 DNS 和代理设置，'
                '确认可以解析下载来源的域名后重试。')
        if 原因=='timeout':
            return ('请检查运行 DSH 的机器的网络或代理连接，稍后重试。'
                '已下载并通过校验的文件会保留。')
        if 原因=='certificate':
            return '请检查运行 DSH 的机器的系统时间、受信任证书和代理设置后重试。'
        if 原因=='http':
            return '请确认下载地址可用、代理可正常连接下载服务，或稍后重试。'
        if 原因=='integrity':
            return '请重试下载。已完成并通过校验的其他文件会保留。'
        if 原因=='storage':
            return '请检查运行 DSH 的机器的剩余磁盘空间，以及模型目录的写入权限后重试。'
        return '请检查运行 DSH 的机器的网络、磁盘空间和模型目录权限后重试。'


class 准备披露(div):
    '准备步骤的展开行。整行可点，收起时不把图标换成箭头'
    def __init__(自身,打开:bool,可展:bool,标题:object,图标:object,收起列:object,步骤体:object,切换:可调用):
        '展开时标题前是上箭头，收起时是状态点'
        自身.切换=切换
        前子=[]
        if 打开:#展开后换成上箭头。共享图标没有常规描边的这一只
            前子.append(svg({
                'width':'14',
                'height':'14',
                'viewBox':'0 0 16 16',
                'fill':'none',
                'aria-hidden':'true',
                'stroke-width':'1',
            },path({
                'd':('M12 10L8.70711 6.70711C8.31658 6.31658 '
                    '7.68342 6.31658 7.29289 6.70711L4 10'),
                'stroke':'currentColor',
            })))
        elif 图标 is not None:#收起时用状态点
            前子.append(图标)
        摘要属性={'class':'summaryRow','data-dsh-css':样式模块}
        摘要样式={
            'display':'flex',
            'align-items':'center',
            'flex':'1',
            'min-width':'0',
            'color':'var(--dsw-alias-label-tertiary)',
        }
        if 可展:#整行可点
            摘要样式['cursor']='pointer'
            摘要属性['role']='button'
            摘要属性['tabindex']='0'
            摘要属性['aria-expanded']='true' if 打开 else 'false'
            摘要属性['data-expandable']='true'
            摘要属性['被点击时']=切换
            摘要属性['键按下时']=自身.按键
        摘要子=[
            span({},*前子,样式={
                'display':'inline-flex',
                'flex':'none',
                'margin-right':'6px',
                'align-items':'center',
            }),
            span({
                'class':'summaryTitle',
                'data-dsh-css':样式模块,
            },标题 or '',样式={
                'font-size':'var(--dsh-content-font-size-secondary, 13px)',
                'line-height':'calc(24px + var(--dsh-content-font-delta, 0px))',
                'color':'inherit',
            }),
        ]
        if 打开 is False:#收起时显示度量
            for 子 in 收起列 or []:
                if 子 is not None:
                    摘要子.append(子)
        摘要条=div(摘要属性,*摘要子,样式=摘要样式)
        内容=[div({},摘要条,样式={
            'display':'flex',
            'align-items':'center',
            'min-width':'0',
        })]
        if 打开 and 步骤体 is not None:#展开体
            内容.append(步骤体)
        根属性={}
        if 打开:#与上游 data-open 一致
            根属性['data-open']='true'
        super().__init__(根属性,*内容,样式={
            'display':'flex',
            'flex-direction':'column',
            'width':'100%',
            'min-width':'0',
        })

    def 按键(自身,事件:object):
        '回车或空格也切换'
        按键名=准备文本工具.读取字段(事件,'key')
        if 按键名!='Enter' and 按键名!=' ':
            return
        if hasattr(事件,'preventDefault'):
            事件.preventDefault()
        自身.切换(事件)


class 步骤行(li):
    '一条准备步骤。进行中的那一步带度量和进度条'
    def __init__(自身,步骤项:object,名称:object,度量:str,准备状态:object,阶段:object):
        '按状态给点色与中文状态名'
        状态=步骤项.状态
        步种类=str(步骤项.种类)
        步名=准备文本工具.步骤句(步骤项.种类,名称)
        if 状态=='complete':
            点态='done'
            状态名='已完成'
        elif 状态=='running':
            点态='ongoing'
            状态名='进行中'
        elif 状态=='failed':
            点态='error'
            状态名='失败'
        elif 状态=='cancelled':
            点态='idle'
            状态名='已取消'
        else:
            点态='idle'
            状态名='未开始'
        格子=[状态点标记(状态=点态,外观='step',边长=16)]
        身子=[span({},步名)]
        if 状态=='running':#正在这一步
            进度子=[度量读数(度量)]
            if (阶段=='downloading' and
                    准备状态.总字节 is not None):
                进度子.append(下载进度(准备状态))
            if 阶段=='downloading':#显示资源名
                资源值=准备状态.资源
                进度子.append(small(
                    {},'' if 资源值 is None else str(资源值)))
            身子.append(div({
                'class':'stepProgress',
                'data-dsh-css':样式模块,
            },*进度子))
        格子.append(div({
            'class':'stepBody',
            'data-dsh-css':样式模块,
        },*身子))
        super().__init__({
            'data-step':步种类,
            'data-step-state':'' if 状态 is None else str(状态),
            'aria-label':步名+' · '+状态名,
        },*格子)
