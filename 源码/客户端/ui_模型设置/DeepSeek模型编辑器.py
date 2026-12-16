'DeepSeek 适配器的模型目录。标识和名称在行上，容量在展开里'
import re
from dataclasses import dataclass
from collections.abc import Callable as 可调用
from pywebbridge.元素 import button,div,p,section,span
from ..ui_基础界面组件 import 图标
from .模型表行 import 模型行,写输入类型
from .编辑器页脚 import 样式模块

__all__=[
    '解析容量','格式化容量','模型草稿表','校验DeepSeek模型',
    '模型目录编辑','DeepSeek模型编辑器规格','读DeepSeek模型编辑器规格',
]

容量模式=re.compile(r'^(\d+(?:\.\d+)?)([km])?$',re.IGNORECASE)
容量尺度={'k':1000,'m':1000000}
行号模式=re.compile(r'^\d+')


def 解析容量(文本):
    '空着表示继承。读不出的容量是 NaN，留给保存时点名这一行'
    修剪=文本.strip()
    if len(修剪)==0:
        return None
    匹配=容量模式.match(修剪)
    if 匹配 is None:
        return float('nan')
    后缀=匹配.group(2)
    尺度=1
    if type(后缀) is str and 后缀.lower() in 容量尺度:
        尺度=容量尺度[后缀.lower()]
    缩放=float(匹配.group(1))*尺度
    if 缩放>=0:
        圆整=int(缩放+0.5)
    else:
        圆整=int(缩放-0.5)
    if abs(缩放-圆整)<1e-6:
        return 圆整
    return 缩放


def 格式化容量(值):
    '能整除 M 或 K 就用后缀。不是正整数就原样'
    if type(值) is bool:
        return str(值)
    整数=None
    if type(值) is int:
        整数=值
    elif type(值) is float and 值==值 and 值==int(值):
        整数=int(值)
    if 整数 is None or 整数<=0:
        return str(值)
    if 整数%容量尺度['m']==0:
        return str(整数//容量尺度['m'])+'M'
    if 整数%容量尺度['k']==0:
        return str(整数//容量尺度['k'])+'K'
    return str(整数)


def 模型草稿表(值):
    '目录值收成对象行。不是对象的项变成空对象，隐藏字段留着'
    if type(值) is not list:
        return []
    结果=[]
    for 项 in 值:
        if type(项) is dict:
            结果.append(项)
        else:
            结果.append({})
    return 结果


def 校验DeepSeek模型(值):
    '适配器额外的约束。继承态没有值就算通过'
    if 值 is None:
        return None
    模型表=模型草稿表(值)
    #整张表里标识去空白后不能重复。没写的名称和窗口不查
    见过=set()
    序号=0
    for 模型 in 模型表:
        标识=模型.get('id')
        修剪=None
        if type(标识) is str:
            修剪=标识.strip()
        if 修剪 is None or len(修剪)==0:
            return {'index':序号,'key':'模型 ID 不能为空。'}
        if 修剪 in 见过:
            return {'index':序号,'key':'模型 ID 不能重复。'}
        见过.add(修剪)
        if 'name' in 模型:
            名称=模型['name']
            if type(名称) is not str or len(名称)==0:
                return {'index':序号,'key':'显示名称不能为空。'}
        if 'contextWindow' in 模型:
            窗=模型['contextWindow']
            合法=False
            if type(窗) is int and 窗>0:
                合法=True
            if type(窗) is float and 窗==窗 and 窗==int(窗) and int(窗)>0:
                合法=True
            if 合法 is False:
                return {
                    'index':序号,
                    'key':'上下文窗口必须是正数，例如 131072、256K 或 1M。',
                }
        if 'maxTokens' in 模型:
            上限=模型['maxTokens']
            合法=False
            if type(上限) is int and 上限>0:
                合法=True
            if type(上限) is float and 上限==上限 and 上限==int(上限):
                if int(上限)>0:
                    合法=True
            if 合法 is False:
                return {
                    'index':序号,
                    'key':'最大输出 token 数必须是正数，例如 8192、64K 或 1M。',
                }
        序号=序号+1
    return None


@dataclass(frozen=True)
class DeepSeek模型编辑器规格:
    '''DeepSeek 模型目录的只读形状。
    models 缺席或不是列表时是空元组；
    overridden 缺席时为假；
    disabled 缺席时不禁用；
    onReset 缺席时没有恢复默认；
    onChange 必需，收到新的模型元组；
    defaultContextWindow 与 defaultMaxTokens 缺席时占位用默认提示。'''
    模型列表:tuple=()
    已覆盖:bool=False
    禁用:bool=False
    重置:object=None
    变更:可调用=None
    默认上下文窗口:object=None
    默认最大输出:object=None


def 读DeepSeek模型编辑器规格(属性):
    '外部份额只在这里读一次，缺席语义见规格的 docstring'
    if type(属性) is not dict:
        raise TypeError('DeepSeek 模型编辑器份额必须是 dict')
    模型表=属性.get('models',())
    if type(模型表) is not list and type(模型表) is not tuple:
        模型表=()
    if 属性.get('onChange') is None:
        raise ValueError('DeepSeek 模型编辑器份额缺少 onChange')
    return DeepSeek模型编辑器规格(
        模型列表=tuple(模型表),
        已覆盖=属性.get('overridden') is True,
        禁用=属性.get('disabled') is True,
        重置=属性.get('onReset'),
        变更=属性['onChange'],
        默认上下文窗口=属性.get('defaultContextWindow'),
        默认最大输出=属性.get('defaultMaxTokens'),
    )


class 模型目录节(section):
    'DeepSeek 目录整块：目录头、每一行与添加钮'
    def __init__(自身,编辑,属性):
        规格=读DeepSeek模型编辑器规格(属性)
        题组=div(
            {'class':'modelCatalogHeading','data-dsh-css':样式模块},
            span({'class':'modelCatalogTitle','data-dsh-css':样式模块},
                '模型目录'),
            span({'class':'modelCatalogMeta','data-dsh-css':样式模块},
                '已自定义模型目录' if 规格.已覆盖 is True
                else '正在使用适配器默认模型'),
        )
        头子=[题组]
        if 规格.已覆盖 is True and 规格.重置 is not None:
            复属性={
                'type':'button',
                'class':'linkButton',
                'data-dsh-css':样式模块,
                '被点击时':规格.重置,
            }
            if 规格.禁用 is True:
                复属性['disabled']=True
            头子.append(button(复属性,'恢复默认模型'))
        子=[div({'class':'modelListHead','data-dsh-css':样式模块},*头子)]
        #目录是空的时，选择器里不会出现模型，目录外的 ID 仍能直接发
        行节点=[]
        序号=0
        for 模型 in 规格.模型列表:
            行节点.append(模型行(编辑.计算行属性(规格,模型,序号)))
            序号=序号+1
        if len(行节点)==0:
            子.append(p({'class':'modelEmpty','data-dsh-css':样式模块},
                '模型选择器中将不显示任何模型；目录外 ID 仍可直接发送。'))
        else:
            子.append(div({'class':'modelList','data-dsh-css':样式模块},
                *行节点))
        加属性={
            'type':'button',
            'class':'addModelButton',
            'data-dsh-css':样式模块,
            '被点击时':编辑.点击_添加按钮,
        }
        if 规格.禁用 is True:
            加属性['disabled']=True
        加子=[]
        加图=图标('plus-16',{'size':14})
        if 加图 is not None:
            加子.append(加图)
        加子.append('添加模型')
        子.append(button(加属性,*加子))
        super().__init__({
            'class':'modelCatalog',
            'data-dsh-css':样式模块,
            'aria-label':'模型目录',
        },*子)


class 模型目录编辑:
    '''DeepSeek 目录的展开与容量原文。
    不是组件：目录长在持有它的那张卡里，卡一刷新就按这里的状态重画整块。'''

    def __init__(自身,刷新):
        '展开按行号，容量原文按 行号:字段。刷新由持有它的那张卡给'
        自身.刷新=刷新#展开这类纯本地开合不换数据，只要重画这一张卡
        自身.已展开=set()
        自身.编辑中={}
        自身.属性=None#这一轮画过的份额，供不在闭包里的动作读

    def 新建目录节(自身,属性):
        '记下这一轮的份额，交出目录整棵'
        自身.属性=属性
        return 模型目录节(自身,属性)

    def 计算行属性(自身,规格,模型,序号):
        '这一行要的字段与动作'
        return {
            'model':模型,
            'position':序号+1,
            'inputField':'inputModalities',
            'expanded':序号 in 自身.已展开,
            'disabled':规格.禁用,
            'reasoningLevels':(),
            'contextWindow':{
                'value':自身.容量文本(序号,模型,'contextWindow'),
                'placeholder':自身.容量占位(规格.默认上下文窗口),
                'onChange':自身.计算改容量回调(规格,序号,'contextWindow'),
            },
            'maxTokens':{
                'value':自身.容量文本(序号,模型,'maxTokens'),
                'placeholder':自身.容量占位(规格.默认最大输出),
                'onChange':自身.计算改容量回调(规格,序号,'maxTokens'),
            },
            'onFieldChange':自身.计算改字段回调(规格,序号),
            'onIdBlur':自身.计算标识离开回调(规格,序号),
            'onInputChange':自身.计算改输入回调(规格,序号),
            'onReasoningChange':自身.计算改推理回调(规格,序号),
            'onToggle':自身.计算切换回调(序号),
            'onRemove':自身.计算移除回调(规格,序号),
        }

    def 容量占位(自身,默认):
        '占位是继承值的短写，没有继承值就用提示'
        if type(默认) is int or type(默认) is float:
            if type(默认) is not bool:
                return 格式化容量(默认)
        return '使用提供商默认值'

    def 容量文本(自身,序号,模型,字段):
        '键入中的原文，否则把存量拼短'
        键=str(序号)+':'+字段
        if 键 in 自身.编辑中:
            return 自身.编辑中[键]
        值=模型.get(字段)
        if type(值) is int or type(值) is float:
            if type(值) is not bool:
                return 格式化容量(值)
        return ''

    def 计算改容量回调(自身,规格,序号,字段):
        '记下原文，并把解析结果写进行'
        def 改容量(文本):
            '收到键入原文'
            自身.编辑中[str(序号)+':'+字段]=文本
            自身.写字段(规格,序号,字段,解析容量(文本))
        return 改容量

    def 计算改字段回调(自身,规格,序号):
        '字段为空就从行里拿掉'
        def 改字段(字段名,取值):
            '写入一个字段'
            自身.写字段(规格,序号,字段名,取值)
        return 改字段

    def 写字段(自身,规格,序号,字段名,取值):
        '替换用户层数组里的这一行'
        下一=[]
        下标=0
        for 项 in 规格.模型列表:
            拷=dict(项)
            if 下标==序号:
                if 取值 is None:
                    if 字段名 in 拷:
                        del 拷[字段名]
                else:
                    拷[字段名]=取值
            下一.append(拷)
            下标=下标+1
        规格.变更(tuple(下一))

    def 计算标识离开回调(自身,规格,序号):
        '首尾空白去掉后再写回'
        def 标识离开(值):
            '标识失焦'
            修剪=值.strip()
            if 修剪!=值:
                自身.写字段(规格,序号,'id',修剪)
        return 标识离开

    def 计算改输入回调(自身,规格,序号):
        '整行替换，保留这一行以外的模型'
        def 改输入(已选):
            '收到新的输入类型'
            当前=None
            if 序号<len(规格.模型列表):
                当前=规格.模型列表[序号]
            if type(当前) is not dict:
                return
            自身.换行(规格,序号,写输入类型(当前,'inputModalities',已选))
        return 改输入

    def 计算改推理回调(自身,规格,序号):
        '写入或去掉 reasoningEfforts'
        def 改推理(条目):
            '收到新的推理档位'
            当前=None
            if 序号<len(规格.模型列表):
                当前=规格.模型列表[序号]
            if type(当前) is not dict:
                return
            下一=dict(当前)
            if 条目 is None:
                if 'reasoningEfforts' in 下一:
                    del 下一['reasoningEfforts']
            else:
                下一['reasoningEfforts']=dict(条目)
            自身.换行(规格,序号,下一)
        return 改推理

    def 换行(自身,规格,序号,下一):
        '整行替换，保留这一行以外的模型'
        结果=[]
        下标=0
        for 项 in 规格.模型列表:
            if 下标==序号:
                结果.append(下一)
            else:
                结果.append(项)
            下标=下标+1
        规格.变更(tuple(结果))

    def 计算切换回调(自身,序号):
        '开着就收，收着就开'
        def 切换():
            '点模型选项'
            if 序号 in 自身.已展开:
                自身.已展开.remove(序号)
            else:
                自身.已展开.add(序号)
            自身.刷新()
        return 切换

    def 计算移除回调(自身,规格,序号):
        '删行后，后面的缓冲和展开行号减一'
        def 移除():
            '点删除模型'
            新缓冲={}
            for 键,文 in 自身.编辑中.items():
                下标=int(键[:键.index(':')])
                if 下标==序号:
                    continue
                if 下标>序号:
                    新键=行号模式.sub(str(下标-1),键,count=1)
                else:
                    新键=键
                新缓冲[新键]=文
            自身.编辑中=新缓冲
            新展开=set()
            for 下标 in 自身.已展开:
                if 下标==序号:
                    continue
                if 下标>序号:
                    新展开.add(下标-1)
                else:
                    新展开.add(下标)
            自身.已展开=新展开
            下一=[]
            下标=0
            for 项 in 规格.模型列表:
                if 下标!=序号:
                    下一.append(dict(项))
                下标=下标+1
            规格.变更(tuple(下一))
        return 移除

    def 点击_添加按钮(自身,事件=None):
        '末尾加一行空标识'
        下一=list(读DeepSeek模型编辑器规格(自身.属性).模型列表)
        下一.append({'id':''})
        读DeepSeek模型编辑器规格(自身.属性).变更(tuple(下一))
