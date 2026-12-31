'Markdown 文本：增量切分、定稿与流式渲染、打开委托栈'
from __future__ import annotations
lazy from dataclasses import dataclass as 数据类
lazy from pywebbridge.元素 import div,元素
lazy from ...组件 import 组件
lazy from ..样式_Markdown文本 import 样式模块,所有样式
lazy from .渲染节点 import (
    文法后端,引用目标,渲染上下文,渲染管线,渲染工具,
)
lazy from .纯文本 import 视图描述器#结构树→元素描述

__all__=[#仅中文公开名
    '未稳定尾部块数','增量Markdown解析器','块键工具',
    'Markdown文本','定稿渲染器','流式渲染器','所有样式',
    'Markdown委托提供方','委托栈',
]

未稳定尾部块数=2


@数据类(frozen=True)
class 增量分块:
    '一次增量解析的结果：已冻结的块、尾部块与代际'
    冻结:tuple
    尾:tuple
    代际:int


@数据类(frozen=True)
class 源码块:
    'mdast 的一块与它的稳定键'
    节点:dict
    键:object


@数据类(frozen=True)
class 块定位:
    '顶层块在源文里的定位，交给渲染管线'
    节点:dict
    键:int


class 块键工具:
    'mdast 节点在增量列表里的稳定键'
    @staticmethod
    def 块键(节点:dict,基址:int,下标:int)->int:
        '绝对源码起始偏移；无 position 则负下标。节点为 dict'
        位=节点.get('position')
        起点=None
        if 位 is not None:
            起=位.get('start')
            if 起 is not None:
                起点=起.get('offset')
        if 起点 is None:
            return -(下标+1)
        return 基址+起点


class 增量Markdown解析器:
    '调用方提供语法；一个实例累计一份流式文档'
    def __init__(自身,解析:object):
        'parse 与渲染这些块共用，切点才一致'
        自身.解析=解析
        自身.上次文本=''
        自身.尾起点=0
        自身.已冻结=[]
        自身.代际=0#代际；非追加重置时递增
        自身.缓存=None

    def 更新(自身,文本:str)->增量分块:
        '相同输入幂等；非追加则换代丢掉冻结前缀'
        if 自身.缓存 is not None and 文本==自身.上次文本:
            return 自身.缓存
        if 文本.startswith(自身.上次文本) is False:
            自身.上次文本=''
            自身.尾起点=0
            自身.已冻结=[]
            自身.代际+=1
        自身.上次文本=文本
        #只重解析尾起点之后，切点前的块冻住
        基址=自身.尾起点
        根=自身.解析(文本[基址:])
        块列=根.get('children')
        块列表=块列 if 块列 is not None else []
        首未稳=max(0,len(块列表)-未稳定尾部块数)
        if 首未稳>0:
            切点块=块列表[首未稳-1]
            位=切点块.get('position')
            终=None
            if 位 is not None:
                止=位.get('end')
                if 止 is not None:
                    终=止.get('offset')
            if 终 is None:#语法省略 position
                首未稳=0
            else:
                for 节点 in 块列表[:首未稳]:
                    自身.已冻结.append(源码块(
                        节点=节点,
                        键=块键工具.块键(节点,基址,len(自身.已冻结)),
                    ))
                自身.尾起点=基址+终#下次只解析切点后
        #切点之后另成尾部，再连同已冻结交回
        尾=[]
        for 下标,节点 in enumerate(块列表[首未稳:]):
            尾.append(源码块(节点=节点,键=块键工具.块键(节点,基址,下标)))
        自身.缓存=增量分块(
            冻结=tuple(自身.已冻结),
            尾=tuple(尾),
            代际=自身.代际,
        )
        return 自身.缓存


class 定稿渲染器:
    '定稿全量渲染：解析、建引用表、渲染顶层块并包边'
    @staticmethod
    def 定稿渲染(文本:str,代码标签:object=None,提及:object=None)->list:
        '含数学解析、引用收集、脚注区，产出结构树'
        根=文法后端.解析GFM含数学(文本)#定稿臂；mdast 根为 dict
        子=根.get('children')
        子=[] if 子 is None else 子
        目标=引用目标()
        目标.收集(子)
        上下文=渲染上下文(False,代码标签,提及,目标)
        定位=[块定位(节点=节点,键=下标) for 下标,节点 in enumerate(子)]
        块=渲染工具.包块子节点(渲染管线.渲染块列表(定位,上下文),False)
        区=渲染管线.渲染脚注区(上下文)
        if 区 is None:
            return 块
        return 块+['\n',区]

    @staticmethod
    def 段落纯文(视图列表:list)->str|None:
        '尾部若只是一段纯文字，返回这段文字。否则 None'
        实质=[]
        for 项 in 视图列表:
            if 项 is None or 项=='\n':
                continue
            实质.append(项)
        if len(实质)!=1 or isinstance(实质[0],dict) is False:
            return None
        项=实质[0]
        if 项.get('type')!='element' or 项.get('tag')!='p':
            return None
        子=项.get('children')
        子=[] if 子 is None else 子
        片=[]
        for 子项 in 子:
            if 子项 is None:
                continue
            if isinstance(子项,str) is False:
                return None
            片.append(子项)
        return ''.join(片)

    @staticmethod
    def 读取代码标签(属性:dict)->object:
        '代码块文字。窄口径 codeLabels 优先，其次整份 labels 里的 code'
        代码标签=属性.get('codeLabels')
        if 代码标签 is not None:
            return 代码标签
        标签=属性.get('labels')
        if type(标签) is dict and type(标签.get('code')) is dict:
            return 标签['code']
        return None


class 流式渲染器:
    '冻结块缓存结构视图；尾部每帧重渲；脚注序号沿冻结延续'

    def __init__(自身,代码标签:object=None):
        '代码标签变了要换实例（上游同）'
        自身.代码标签=代码标签
        自身.解析器=增量Markdown解析器(文法后端.解析GFM)#流式臂
        自身.代际=-1
        自身.已冻计数=0
        自身.冻结视图=[]
        自身.冻结目标=引用目标()
        自身.冻结脚注序=[]
        自身.冻结脚注计={}
        自身.上次文本=None
        自身.上次结果=[]
        自身.尾视图=[]
        自身.脚视图=None

    def 更新(自身,文本:str)->list:
        '同文本幂等。入参仍是这一帧的累计文本'
        if 文本==自身.上次文本:
            return 自身.上次结果
        #代际变了就丢掉冻结缓存
        分割=自身.解析器.更新(文本)
        冻结=分割.冻结
        尾=分割.尾
        代=分割.代际
        if 代!=自身.代际:
            自身.代际=代
            自身.已冻计数=0
            自身.冻结视图=[]
            自身.冻结目标=引用目标()
            自身.冻结脚注序=[]
            自身.冻结脚注计={}
        新冻=冻结[自身.已冻计数:]
        自身.冻结目标.收集([块.节点 for 块 in 新冻])
        帧目标=引用目标.从表(
            dict(自身.冻结目标.定义),
            dict(自身.冻结目标.脚注),
        )
        帧目标.收集([块.节点 for 块 in 尾])
        #新冻的块追加进缓存，脚注序号接着累
        if len(新冻)>0:
            冻上下文=渲染上下文(True,自身.代码标签,None,帧目标)
            冻上下文.脚注序=自身.冻结脚注序
            冻上下文.脚注计=自身.冻结脚注计
            批=list(自身.冻结视图)
            for 元 in 渲染管线.渲染块列表(新冻,冻上下文):
                if len(批)>0:
                    批.append('\n')
                批.append(元)
            自身.冻结视图=批
            自身.已冻计数=len(冻结)
        #尾部单独渲染，再接到冻结视图后面
        尾上下文=渲染上下文(True,自身.代码标签,None,帧目标)
        尾上下文.脚注序=list(自身.冻结脚注序)#拷序（尾可增）
        尾上下文.脚注计=dict(自身.冻结脚注计)
        尾视图=渲染管线.渲染块列表(尾,尾上下文)
        自身.尾视图=尾视图
        出=list(自身.冻结视图)
        for 元 in 尾视图:
            if len(出)>0:
                出.append('\n')
            出.append(元)
        区=渲染管线.渲染脚注区(尾上下文)#脚注（含冻结序号）
        自身.脚视图=区
        if 区 is not None:
            if len(出)>0:
                出.append('\n')
            出.append(区)
        自身.上次文本=文本
        自身.上次结果=出
        return 出


@数据类(frozen=True)
class Markdown文本规格:
    '一轮 Markdown 文本的只读形状。text 缺席为空串，streaming 只有真才算'
    文本:str=''
    流式:bool=False
    代码标签:object=None
    文件提及:object=None

    @classmethod
    def 从份额(类,属性:dict)->Markdown文本规格:
        '外部份额只在这里读一次。codeLabels 优先，其次 labels 里的 code'
        if type(属性) is not dict:
            raise TypeError('Markdown文本份额必须是 dict')
        文本=属性.get('text')
        代码标签=定稿渲染器.读取代码标签(属性)
        return 类(
            文本='' if 文本 is None else str(文本),
            流式=bool(属性.get('streaming')),
            代码标签=代码标签,
            文件提及=属性.get('fileMentions'),
        )

    def 正文类名(自身)->str:
        '流式时多一个类。根要带 markdown 类，样式表才选中'
        if 自身.流式:
            return 'markdown 流式'
        return 'markdown'


class Markdown文本(组件):
    '流式冻结块只算一次；定稿与流式都只交一棵描述'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存份额与流式增量态，不建节点'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.流式器=None#流式缓存，代码标签换了就换实例
        自身.流式键=None

    def 渲染(自身)->元素:
        '正文根带类名与样式模块，里面的块由结构树摊成'
        规格=Markdown文本规格.从份额(自身.属性)
        if 规格.流式:
            if 自身.流式器 is None or 自身.流式键!=规格.代码标签:
                自身.流式器=流式渲染器(规格.代码标签)
                自身.流式键=规格.代码标签
            子=视图描述器.描述视图(自身.流式器.更新(规格.文本))
        else:
            自身.流式器=None#离开流式就丢掉增量态
            自身.流式键=None
            子=视图描述器.描述视图(定稿渲染器.定稿渲染(规格.文本,规格.代码标签,规格.文件提及))
        return div({'class':规格.正文类名(),'data-dsh-css':样式模块},*子)


class Markdown委托提供方:
    '一块 Markdown 的打开委托。描述式后不再包住子树'

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存委托参数'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        自身.属性=合并
        自身.已进=False

    def 委托(自身)->dict:
        '这一层的委托字典'
        属性=自身.属性
        return {
            'openExternalLink':属性.get('openExternalLink'),
            'openFile':属性.get('openFile'),
            'fileImages':属性.get('fileImages'),
        }

    def 进入(自身)->dict:
        '压栈并返回这一层的委托。重复进入不重复压'
        if 自身.已进:
            return 委托栈.当前[-1]
        委托栈.当前.append(自身.委托())
        自身.已进=True
        return 委托栈.当前[-1]

    def 更新(自身,属性:dict|None=None,**关键字参数:object)->dict:
        '只换栈顶委托，不重进'
        if 属性 is None and len(关键字参数)==0:
            return 自身.委托()
        if 属性 is None:
            新=dict(自身.属性)
        else:
            新=dict(属性)
        新.update(关键字参数)
        自身.属性=新
        if 自身.已进:
            委托栈.当前[-1]=自身.委托()
        return 自身.委托()

    def 拆除(自身):
        '离开这一层时弹出。重复调用是空操作'
        if 自身.已进:
            委托栈.当前.pop()
            自身.已进=False


class 委托栈:
    'Markdown 打开委托的栈。外面没有提供方时是空能力'
    空委托={
        'openExternalLink':None,
        'openFile':None,
        'fileImages':None,
    }#外面没有提供方时的委托
    当前=[空委托]#委托栈

    @classmethod
    def 读取(类)->dict:
        '最近一层委托。外面没有提供方时是空能力'
        return 类.当前[-1]

