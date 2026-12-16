'纯文本抽取、结构树到元素描述、视口高亮。展示层的纯函数与按页缓存'
from weakref import WeakKeyDictionary as 弱引用键字典
from pywebbridge.元素 import span,text
from ...异常 import 基础界面错误
from ....样式工具 import 标签表
from ....样式工具 import 开交叉观察
from ..语法扩展.高亮 import 支持高亮
from .渲染节点 import 解析GFM#流式 GFM 解析
from .代码块 import 描述代码块,描述结构化块

__all__=['抽取Markdown纯文本','内联文本','块文本','描述视图','使用视口高亮']#仅中文公开名

def 节点值(节点):
    'value，缺则空串'
    值=节点.get('value')
    return '' if 值 is None else 值

def 列出子节点(节点):
    'children，缺则空表'
    列=节点.get('children')
    return 列 if 列 is not None else []

def 内联文本(节点):
    '链接取标签、图片取 alt、代码取源。节点为 dict'
    类型=节点.get('type')
    if 类型 in ('text','inlineCode','code'):
        return 节点值(节点)
    if 类型 in ('image','imageReference'):
        替代=节点.get('alt')
        return '' if 替代 is None else 替代
    if 类型=='break':
        return '\n'
    if 类型=='html':
        return 节点值(节点)
    出=''
    for 子项 in 列出子节点(节点):
        出+=内联文本(子项)
    return 出

def 压紧内联(文本):
    '连续空白→单空格，再 trim'
    出=[]
    空白=False
    for 字 in 文本:
        if 字.isspace():#Unicode 空白；上游 \\s 只认 ASCII
            空白=True
        else:
            if 空白 and len(出)>0:
                出.append(' ')
            空白=False
            出.append(字)
    return ''.join(出).strip()

def 块文本(节点):
    '块之间空行、列表项换行、表单元格制表符'
    类型=节点.get('type')
    子=列出子节点(节点)
    #容器块先收齐非空子块再拼接
    if 类型 in ('root','blockquote'):
        段列表=[]
        for 子项 in 子:
            段=块文本(子项)
            if 段!='':
                段列表.append(段)
        return '\n\n'.join(段列表)
    #段落、标题和围栏不再往下拆
    if 类型 in ('paragraph','heading'):
        return 压紧内联(内联文本(节点))
    if 类型=='code':
        return 节点值(节点).strip()
    #列表先收齐再拼接
    if 类型=='list':
        段列表=[]
        for 子项 in 子:
            段=块文本(子项)
            if 段!='':
                段列表.append(段)
        return '\n'.join(段列表)
    if 类型=='listItem':
        段列表=[]
        for 子项 in 子:
            段=块文本(子项)
            if 段!='':
                段列表.append(段)
        return ' '.join(段列表)
    #表先收齐再拼接
    if 类型=='table':
        段列表=[]
        for 子项 in 子:
            段=块文本(子项)
            if 段!='':
                段列表.append(段)
        return '\n'.join(段列表)
    if 类型=='tableRow':
        格=[]
        for 子项 in 子:
            格.append(块文本(子项))
        return '\t'.join(格)
    if 类型=='tableCell':
        return 压紧内联(内联文本(节点))
    #没有可见正文的块留空，其余改走内联
    if 类型=='html':
        return 节点值(节点)
    if 类型 in ('thematicBreak','definition'):
        return ''
    return 压紧内联(内联文本(节点))

def 找首段(节点):
    '深度优先找首个非空段落'
    if ('type' in 节点) and 节点['type']=='paragraph':
        文=压紧内联(内联文本(节点))
        if 文!='':
            return 文
    for 子 in 列出子节点(节点):
        文=找首段(子)
        if 文 is not None:
            return 文
    return None

def 整篇文本(根):
    '去行首尾空白、连续空行压成一段、再 trim'
    行列表=[]
    for 行 in 块文本(根).split('\n'):
        行列表.append(行.strip())
    拼='\n'.join(行列表)
    while '\n\n\n' in 拼:
        拼=拼.replace('\n\n\n','\n\n')
    return 拼.strip()

def 抽取Markdown纯文本(源文,选项=None):
    '整篇、首条可见行、或首个语义段落。选项为 dict'
    选项=选项 if 选项 is not None else {}
    模式=选项['mode'] if 'mode' in 选项 else 'all'
    根=解析GFM(源文)
    全部=整篇文本(根)
    if 模式=='all':
        return 全部
    if 模式=='first-line':
        for 行 in 全部.split('\n'):
            if 行!='':
                return 行
        return ''
    if 模式=='first-paragraph':
        段=找首段(根)
        if 段 is not None:
            return 段
        for 行 in 全部.split('\n'):#没有段落时回退第一条非空行
            if 行!='':
                return 行
        return ''
    return 全部#未识别的模式仍返回整篇

def 描述视图(节点):
    '把结构树摊成元素描述列表。字符串成文本节点，未知项丢弃'
    if 节点 is None:
        return []
    if type(节点) in (list,tuple):
        出=[]
        for 项 in 节点:
            出.extend(描述视图(项))
        return 出
    if type(节点) is str:
        if 节点=='':
            return []
        return [text(节点)]#显式文本节点，避免按 html 解释
    if type(节点) is not dict:#已经是元素描述等外部对象
        return [节点]
    种=节点.get('type')
    if 种=='fragment':
        return 描述视图(节点['children'] if 'children' in 节点 else None)
    if 种=='element':
        return [描述元素(节点)]
    if 种=='widget':
        return 描述部件(节点,节点['widget'] if 'widget' in 节点 else None)
    if 种 in ('代码块','结构化块'):#种类名本身就是部件名
        return 描述部件(节点,种)
    return []

def 描述元素(节点):
    '元素属性进描述，style 原样交给元素构造器'
    标=节点.get('tag')
    if 标 is None:
        标='span'
    原属性=节点.get('props')
    if type(原属性) is not dict:
        原属性={}
    属性,样式=读元素属性(原属性)
    类=标签表[标] if 标 in 标签表 else span
    子=描述视图(节点['children'] if 'children' in 节点 else None)
    return 类(属性,*子,样式=样式)

def 读元素属性(原属性):
    'style 单独交给构造器，其余原样进属性表'
    属性={}
    样式=None
    for 名,值 in 原属性.items():
        if 名=='style':
            样式=值
            continue
        if 名.endswith('时') and callable(值) is False:#事件键只收函数
            continue
        属性[名]=值
    return 属性,样式

def 描述部件(节点,名):
    '交给各自组件的纯描述函数，返回 None 时丢弃'
    属性=节点.get('props')
    if type(属性) is not dict:
        属性={}
    if 名=='代码块':
        描述=描述代码块(属性)
    elif 名=='结构化块':
        描述=描述结构化块(属性)
    else:
        return []
    if 描述 is None:
        return []
    return [描述]

#一张页面一个观察器和一张待激活表。多页并存时各用各的，不共用同一份全局
_页表=弱引用键字典()

def _页状态(窗口):
    '这一页的观察器和待激活表。第一次要的时候建'
    已有=_页表.get(窗口)
    if 已有 is None:
        已有={'观察':None,'激活表':{}}
        _页表[窗口]=已有
    return 已有

def 观察器(窗口):
    '这一页一份。相交过一次就不再观察'
    状态=_页状态(窗口)
    if 状态['观察'] is not None:
        return 状态['观察']
    def 回调(记录,观察者=None):
        '第一次进入视口就激活并卸掉'
        激活表=状态['激活表']
        序=0
        长度=记录.length
        while 序<长度:
            条=记录[序]
            序+=1
            if not 条.isIntersecting:
                continue
            目标=条.target
            函数=激活表.get(目标)
            if 函数 is None:
                continue
            del 激活表[目标]
            观察者.unobserve(目标)
            函数()
        if len(激活表)==0:
            观察者.disconnect()
            状态['观察']=None
    状态['观察']=开交叉观察(窗口,回调)
    return 状态['观察']

def 使用视口高亮(元素,语言,激活):
    '支持的语言第一次进视口才激活。没有 IntersectionObserver 就立刻激活。返回拆除函数'
    if not 支持高亮(语言):
        return lambda: None
    if 元素 is None:
        return lambda: None
    窗口=元素.ownerDocument.defaultView
    if 窗口 is None:
        raise 基础界面错误('视口高亮的元素没有页面')
    状态=_页状态(窗口)
    器=观察器(窗口)
    if 器 is None:
        激活()
        return lambda: None
    激活表=状态['激活表']
    激活表[元素]=激活
    器.observe(元素)
    def 拆除():
        '还没激活就取消观察'
        if 元素 in 激活表:
            del 激活表[元素]
        if 状态['观察'] is not None:
            状态['观察'].unobserve(元素)
    return 拆除
