'present 调用的状态行，以及可展开的结果文本'
from __future__ import annotations
lazy import json
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import button,div,pre,span
lazy from ..ui_基础界面组件 import 描边图标工具
lazy from ..ui_基础界面组件 import 披露条,披露行样式表
lazy from ..ui_基础界面组件 import 组件
lazy from ...基础设施.通用工具 import 紧凑json编码
lazy from .样式_呈现行 import 样式模块,所有样式 as 呈现行样式表

__all__=['呈现行','样式模块','所有样式']

所有样式=(*呈现行样式表,*披露行样式表)

阶段标题=frozendict({
    'preparing':'准备交付',
    'running':'正在交付',
    'stopped':'已中断',
    'error':'交付失败',
    'ok':'已交付',
})


@数据类(frozen=True)
class 呈现规格:
    '''一条 present 调用的只读形状。
    阶段是 preparing、running、ok、error 或 stopped，
    路径文是参数里写好的文件路径列表，没写完时原样是参数原文，
    详情是展开后要显示的结果，空串表示不可展开，
    可检视表示这一条能跳到调用详情。'''
    阶段:str
    路径文:str
    详情:str
    可检视:bool


def 读呈现规格(属性:object)->呈现规格:
    '''外部份额只在这里读一次。
    属性不是 dict 时抛 TypeError。
    phase 为 preparing 时不读块，只画静止行。
    block 缺席或没有 kind 时算还在运行，argsRaw 缺席当空串。
    已结算的块按 error.code 为 interrupted 判中断，否则按 isError 判失败；
    参数原文先取 call.argsRaw，再取块自己的 argsRaw；
    内容项是文本就用 text，其余用紧凑 JSON 编码。
    inspect 可调用时才有查看调用。
    '''
    if type(属性) is not dict:
        raise TypeError('呈现行的份额必须是 dict')
    阶段=属性.get('phase')
    可检视=False
    检视=属性.get('inspect')
    if callable(检视):
        可检视=True
    if 阶段=='preparing':
        return 呈现规格(
            阶段='preparing',路径文='',详情='',可检视=False)
    块=属性.get('block')
    if type(块) is not dict:
        块=None
    已结算=块 is not None and 'kind' in 块
    if 已结算 is not True:
        阶段名='running'
        参数原文=''
        if 块 is not None:
            原文=块.get('argsRaw')
            if type(原文) is str:
                参数原文=原文
        输出=''
        错误=None
    else:
        错误=块.get('error')
        if type(错误) is not dict:
            错误=None
        中断=错误 is not None and 错误.get('code')=='interrupted'
        失败=块.get('isError') is True
        if 中断:
            阶段名='stopped'
        elif 失败:
            阶段名='error'
        else:
            阶段名='ok'
        参数原文=''
        调用=块.get('call')
        if type(调用) is dict and type(调用.get('argsRaw')) is str:
            参数原文=调用['argsRaw']
        if 参数原文=='' and type(块.get('argsRaw')) is str:
            参数原文=块['argsRaw']
        段=[]
        原始内容=块.get('content')
        if type(原始内容) is list:
            for 项 in 原始内容:
                if type(项) is dict and 项.get('type')=='text':
                    段.append(项.get('text',''))
                else:
                    段.append(紧凑json编码(项))
        输出='\n'.join(段)
    if 输出!='':
        详情=输出
    elif 已结算 is True and 错误 is not None:
        名=错误.get('name','')
        码=错误.get('code','')
        详情=str(名)+': '+str(码)
    else:
        详情=''
    #参数原文写成 JSON 时取文件路径列表，没写完就原样显示
    路径文=参数原文
    参数=None
    try:
        参数=json.loads(参数原文)
    except Exception:
        参数=None
    if type(参数) is dict and 'files' in 参数:
        if type(参数['files']) is list:
            路径表=[]
            for 文件 in 参数['files']:
                if type(文件) is dict and 'path' in 文件:
                    if type(文件['path']) is str:
                        路径表.append(文件['path'])
            路径文=', '.join(路径表)
    return 呈现规格(
        阶段=阶段名,
        路径文=路径文,
        详情=详情,
        可检视=可检视,
    )


def 交付图标()->object:
    '上游 IconDeliverDocRegular。基础界面组件还没有这个公开函数'
    return 描边图标工具.描边图标({'size':14},'0 0 16 16',[
        'M6.15479 4.91687H9.84543',
        'M11.8798 9.55347V2.71525C11.8798 2.37416 11.564 2.09766 11.1744 2.09766H4.82577C4.43618 2.09766 4.12036 2.37416 4.12036 2.71525V9.55347',
        'M2.28735 13.8022V8.84792C2.28735 8.77514 2.36262 8.72673 2.42884 8.75693L13.2936 13.7112C13.3914 13.7558 13.3596 13.9022 13.2521 13.9022H2.38735C2.33213 13.9022 2.28735 13.8575 2.28735 13.8022Z',
        'M7.46929 10.979L13.5783 8.7416C13.6435 8.7177 13.7126 8.76601 13.7126 8.83551L13.7125 13.8022C13.7125 13.8574 13.6678 13.9022 13.6125 13.9022H7.99999',
        'M6.15479 7.2395H9.05644',
    ],16,1)


class 呈现行(组件):
    '一条 present 调用。准备中是静止行，开始后可展开结果'
    __样式表__=所有样式
    必需份额=('phase','block')

    def __init__(自身,属性:dict):
        '展开状态跟着这一条调用'
        super().__init__(属性)
        自身.展开=False

    def 渲染(自身)->object:
        '图标在前，披露行在后，两样装进同一棵根'
        规格=读呈现规格(自身.属性)
        根属性={
            'class':'root',
            'data-dsh-css':样式模块,
            'data-tool':'present',
            'data-state':规格.阶段,
        }
        if 规格.阶段=='preparing':
            根属性['aria-label']='准备交付'
            return div(根属性,
                交付图标(),
                披露条('交付文件',打开=False,可展=False))
        打开=自身.展开 and 规格.详情!=''
        子=[]
        if 打开 is True:
            子.append(pre({
                'data-dsh-css':样式模块,
                'class':'output',
            },规格.详情))
            if 规格.可检视 is True:
                子.append(button({
                    'data-dsh-css':样式模块,
                    'class':'inspect',
                    'type':'button',
                    '被点击时':自身.点击_检视按钮,
                },'查看调用'))
        摘要=span({
            'data-dsh-css':样式模块,
            'class':'summary',
        },span({},阶段标题[规格.阶段]),
            span({
                'data-dsh-css':样式模块,
                'class':'paths',
            },规格.路径文))
        行=披露条(
            '交付文件',
            打开=打开,
            可展=规格.详情!='',
            折叠=摘要,
            子=子,
            切换=自身.切换,
        )
        return div(根属性,交付图标(),行)

    def 切换(自身,事件:object=None):
        '展开或收起结果'
        自身.展开=自身.展开 is not True
        自身.刷新()

    def 点击_检视按钮(自身,事件:object=None):
        '查看这次调用'
        检视=自身.属性.get('inspect')
        if callable(检视):
            检视()
