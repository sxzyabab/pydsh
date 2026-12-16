'Markdown 文本：增量切分、定稿与流式渲染、打开委托栈'
from pywebbridge.元素 import div
from ...组件 import 组件
from ..样式_Markdown文本 import 样式模块,所有样式
from .渲染节点 import (
    解析GFM,解析GFM含数学,建引用目标,收集引用目标,    渲染块列表,包块子节点,渲染脚注区,
)
from .纯文本 import 描述视图#结构树→元素描述

__all__=[#仅中文公开名
    '未稳定尾部块数','增量Markdown解析器','块键',
    'Markdown文本','定稿渲染','流式渲染器','段落纯文','正文类名','所有样式',
    'Markdown委托提供方','读取Markdown委托',
]

未稳定尾部块数=2

def 块键(节点,基址,下标):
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
    def __init__(自身,解析):
        'parse 与渲染这些块共用，切点才一致'
        自身.解析=解析
        自身.上次文本=''
        自身.尾起点=0
        自身.已冻结=[]
        自身.代际=0#代际；非追加重置时递增
        自身.缓存=None

    def 更新(自身,文本):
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
                    自身.已冻结.append({
                        'node':节点,
                        'key':块键(节点,基址,len(自身.已冻结)),
                    })
                自身.尾起点=基址+终#下次只解析切点后
        #切点之后另成尾部，再连同已冻结交回
        尾=[]
        for 下标,节点 in enumerate(块列表[首未稳:]):
            尾.append({'node':节点,'key':块键(节点,基址,下标)})
        自身.缓存={
            'frozen':list(自身.已冻结),
            'tail':尾,
            'generation':自身.代际,
        }
        return 自身.缓存

def 定稿渲染(文本,代码标签=None,提及=None):
    '含数学解析、引用收集、脚注区，产出结构树'
    根=解析GFM含数学(文本)#定稿臂；mdast 根为 dict
    子=根.get('children')
    子=[] if 子 is None else 子
    目标=建引用目标()
    收集引用目标(子,目标)
    上下文={
        'streaming':False,
        'codeLabels':代码标签,
        'fileMentions':提及,
        'targets':目标,
        'footnoteOrder':[],
        'footnoteCounts':{},
    }
    定位=[{'node':节点,'key':下标} for 下标,节点 in enumerate(子)]
    块=包块子节点(渲染块列表(定位,上下文),False)
    区=渲染脚注区(上下文)
    if 区 is None:
        return 块
    return 块+['\n',区]

def 正文类名(属性):
    '流式时多一个类。根要带 markdown 类，样式表才选中'
    if 属性.get('streaming'):
        return 'markdown 流式'
    return 'markdown'

def 段落纯文(视图列表):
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

def 读取代码标签(属性):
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

    def __init__(自身,代码标签=None):
        '代码标签变了要换实例（上游同）'
        自身.代码标签=代码标签
        自身.解析器=增量Markdown解析器(解析GFM)#流式臂
        自身.代际=-1
        自身.已冻计数=0
        自身.冻结视图=[]
        自身.冻结目标=建引用目标()
        自身.冻结脚注序=[]
        自身.冻结脚注计={}
        自身.上次文本=None
        自身.上次结果=[]
        自身.尾视图=[]
        自身.脚视图=None

    def 更新(自身,文本):
        '同文本幂等。入参仍是这一帧的累计文本'
        if 文本==自身.上次文本:
            return 自身.上次结果
        #代际变了就丢掉冻结缓存
        分割=自身.解析器.更新(文本)
        冻结=分割['frozen']
        尾=分割['tail']
        代=分割['generation']
        if 代!=自身.代际:
            自身.代际=代
            自身.已冻计数=0
            自身.冻结视图=[]
            自身.冻结目标=建引用目标()
            自身.冻结脚注序=[]
            自身.冻结脚注计={}
        新冻=冻结[自身.已冻计数:]
        收集引用目标([块['node'] for 块 in 新冻],自身.冻结目标)
        帧目标={
            'definitions':dict(自身.冻结目标['definitions']),
            'footnotes':dict(自身.冻结目标['footnotes']),
        }
        收集引用目标([块['node'] for 块 in 尾],帧目标)
        #新冻的块追加进缓存，脚注序号接着累
        if len(新冻)>0:
            冻上下文={
                'streaming':True,
                'codeLabels':自身.代码标签,
                'fileMentions':None,#流式无提及
                'targets':帧目标,
                'footnoteOrder':自身.冻结脚注序,
                'footnoteCounts':自身.冻结脚注计,
            }
            批=list(自身.冻结视图)
            for 元 in 渲染块列表(新冻,冻上下文):
                if len(批)>0:
                    批.append('\n')
                批.append(元)
            自身.冻结视图=批
            自身.已冻计数=len(冻结)
        #尾部单独渲染，再接到冻结视图后面
        尾上下文={
            'streaming':True,
            'codeLabels':自身.代码标签,
            'fileMentions':None,#流式无提及
            'targets':帧目标,
            'footnoteOrder':list(自身.冻结脚注序),#拷序（尾可增）
            'footnoteCounts':dict(自身.冻结脚注计),
        }
        尾视图=渲染块列表(尾,尾上下文)
        自身.尾视图=尾视图
        出=list(自身.冻结视图)
        for 元 in 尾视图:
            if len(出)>0:
                出.append('\n')
            出.append(元)
        区=渲染脚注区(尾上下文)#脚注（含冻结序号）
        自身.脚视图=区
        if 区 is not None:
            if len(出)>0:
                出.append('\n')
            出.append(区)
        自身.上次文本=文本
        自身.上次结果=出
        return 出

class Markdown文本(组件):
    '流式冻结块只算一次；定稿与流式都只交一棵描述'
    __样式表__=所有样式

    def __init__(自身,属性=None,**关键字参数):
        '只存份额与流式增量态，不建节点'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.流式器=None#流式缓存，代码标签换了就换实例
        自身.流式键=None

    def 渲染(自身):
        '正文根带类名与样式模块，里面的块由结构树摊成'
        属性=自身.属性
        文本=属性.get('text')
        文本='' if 文本 is None else 文本
        代码标签=读取代码标签(属性)
        if 属性.get('streaming'):
            if 自身.流式器 is None or 自身.流式键!=代码标签:
                自身.流式器=流式渲染器(代码标签)
                自身.流式键=代码标签
            子=描述视图(自身.流式器.更新(文本))
        else:
            自身.流式器=None#离开流式就丢掉增量态
            自身.流式键=None
            子=描述视图(定稿渲染(文本,代码标签,属性.get('fileMentions')))
        return div({'class':正文类名(属性),'data-dsh-css':样式模块},*子)

空委托={
    'openExternalLink':None,
    'openFile':None,
    'fileImages':None,
}#外面没有提供方时的委托
当前=[空委托]#委托栈

class Markdown委托提供方:
    '一块 Markdown 的打开委托。描述式后不再包住子树'

    def __init__(自身,属性=None,**关键字参数):
        '只存委托参数'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        自身.属性=合并
        自身.已进=False

    def 委托(自身):
        '这一层的委托字典'
        属性=自身.属性
        外链=属性.get('openExternalLink')
        打开=属性.get('openFile')
        图=属性.get('fileImages')
        return {
            'openExternalLink':外链,
            'openFile':打开,
            'fileImages':图,
        }

    def 进入(自身):
        '压栈并返回这一层的委托。重复进入不重复压'
        if 自身.已进:
            return 当前[-1]
        当前.append(自身.委托())
        自身.已进=True
        return 当前[-1]

    def 更新(自身,属性=None,**关键字参数):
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
            当前[-1]=自身.委托()
        return 自身.委托()

    def 拆除(自身):
        '离开这一层时弹出。重复调用是空操作'
        if 自身.已进:
            当前.pop()
            自身.已进=False

def 读取Markdown委托():
    '最近一层委托。外面没有提供方时是空能力'
    return 当前[-1]
