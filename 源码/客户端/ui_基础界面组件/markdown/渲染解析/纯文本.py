'纯文本抽取、结构树到元素描述、视口高亮。展示层的纯函数与按页缓存'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from weakref import WeakKeyDictionary as 弱引用键字典
lazy from pywebbridge.元素 import span,text
lazy from ...异常 import 基础界面错误
lazy from ....样式工具 import 元素构造器表
lazy from ....样式工具 import 页面样式工具
lazy from ..语法扩展.高亮 import 语言登记
lazy from .渲染节点 import 文法后端#流式 GFM 解析
lazy from .代码块 import 代码块规格,代码块视图,结构化块规格,结构化块视图
if 仅类型检查:
    from pywebbridge import JavaScript对象
    from pywebbridge.元素 import 元素

__all__=['文本抽取器','视图描述器','视口高亮']#仅中文公开名


class 文本抽取器:
    'mdast 节点到纯文字。行内一层与块一层分开'
    @staticmethod
    def 节点值(节点:dict)->str:
        'value，缺则空串'
        值=节点.get('value')
        return '' if 值 is None else 值

    @staticmethod
    def 列出子节点(节点:dict)->list:
        'children，缺则空表'
        列=节点.get('children')
        return 列 if 列 is not None else []

    @classmethod
    def 内联文本(类,节点:dict)->str:
        '链接取标签、图片取 alt、代码取源。节点为 dict'
        类型=节点.get('type')
        if 类型 in ('text','inlineCode','code'):
            return 类.节点值(节点)
        if 类型 in ('image','imageReference'):
            替代=节点.get('alt')
            return '' if 替代 is None else 替代
        if 类型=='break':
            return '\n'
        if 类型=='html':
            return 类.节点值(节点)
        出=''
        for 子项 in 类.列出子节点(节点):
            出+=类.内联文本(子项)
        return 出

    @staticmethod
    def 压紧内联(文本:str)->str:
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

    @classmethod
    def 块文本(类,节点:dict)->str:
        '块之间空行、列表项换行、表单元格制表符'
        类型=节点.get('type')
        子=类.列出子节点(节点)
        #容器块先收齐非空子块再拼接
        if 类型 in ('root','blockquote'):
            段列表=[]
            for 子项 in 子:
                段=类.块文本(子项)
                if 段!='':
                    段列表.append(段)
            return '\n\n'.join(段列表)
        #段落、标题和围栏不再往下拆
        if 类型 in ('paragraph','heading'):
            return 类.压紧内联(类.内联文本(节点))
        if 类型=='code':
            return 类.节点值(节点).strip()
        #列表先收齐再拼接
        if 类型=='list':
            段列表=[]
            for 子项 in 子:
                段=类.块文本(子项)
                if 段!='':
                    段列表.append(段)
            return '\n'.join(段列表)
        if 类型=='listItem':
            段列表=[]
            for 子项 in 子:
                段=类.块文本(子项)
                if 段!='':
                    段列表.append(段)
            return ' '.join(段列表)
        #表先收齐再拼接
        if 类型=='table':
            段列表=[]
            for 子项 in 子:
                段=类.块文本(子项)
                if 段!='':
                    段列表.append(段)
            return '\n'.join(段列表)
        if 类型=='tableRow':
            格=[]
            for 子项 in 子:
                格.append(类.块文本(子项))
            return '\t'.join(格)
        if 类型=='tableCell':
            return 类.压紧内联(类.内联文本(节点))
        #没有可见正文的块留空，其余改走内联
        if 类型=='html':
            return 类.节点值(节点)
        if 类型 in ('thematicBreak','definition'):
            return ''
        return 类.压紧内联(类.内联文本(节点))

    @classmethod
    def 找首段(类,节点:dict)->str|None:
        '深度优先找首个非空段落'
        if ('type' in 节点) and 节点['type']=='paragraph':
            文=类.压紧内联(类.内联文本(节点))
            if 文!='':
                return 文
        for 子 in 类.列出子节点(节点):
            文=类.找首段(子)
            if 文 is not None:
                return 文
        return None

    @classmethod
    def 整篇文本(类,根:dict)->str:
        '去行首尾空白、连续空行压成一段、再 trim'
        行列表=[]
        for 行 in 类.块文本(根).split('\n'):
            行列表.append(行.strip())
        拼='\n'.join(行列表)
        while '\n\n\n' in 拼:
            拼=拼.replace('\n\n\n','\n\n')
        return 拼.strip()

    @classmethod
    def 抽取(类,源文:str,选项:dict|None=None)->str:
        '整篇、首条可见行、或首个语义段落。选项为 dict'
        选项=选项 if 选项 is not None else {}
        模式=选项['mode'] if 'mode' in 选项 else 'all'
        根=文法后端.解析GFM(源文)
        全部=类.整篇文本(根)
        if 模式=='all':
            return 全部
        if 模式=='first-line':
            for 行 in 全部.split('\n'):
                if 行!='':
                    return 行
            return ''
        if 模式=='first-paragraph':
            段=类.找首段(根)
            if 段 is not None:
                return 段
            for 行 in 全部.split('\n'):#没有段落时回退第一条非空行
                if 行!='':
                    return 行
            return ''
        return 全部#未识别的模式仍返回整篇


class 视图描述器:
    '结构树摊成元素描述。字符串成文本节点，未知项丢弃'
    @classmethod
    def 描述视图(类,节点:object)->list:
        '把结构树摊成元素描述列表'
        if 节点 is None:
            return []
        if type(节点) in (list,tuple):
            出=[]
            for 项 in 节点:
                出.extend(类.描述视图(项))
            return 出
        if type(节点) is str:
            if 节点=='':
                return []
            return [text(节点)]#显式文本节点，避免按 html 解释
        if type(节点) is not dict:#已经是元素描述等外部对象
            return [节点]
        种=节点.get('type')
        if 种=='fragment':
            return 类.描述视图(节点['children'] if 'children' in 节点 else None)
        if 种=='element':
            return [类.描述元素(节点)]
        if 种=='widget':
            return 类.描述部件(节点,节点['widget'] if 'widget' in 节点 else None)
        if 种 in ('代码块','结构化块'):#种类名本身就是部件名
            return 类.描述部件(节点,种)
        return []

    @classmethod
    def 描述元素(类,节点:dict)->元素:
        '元素属性进描述，style 原样交给元素构造器'
        标=节点.get('tag')
        if 标 is None:
            标='span'
        原属性=节点.get('props')
        if type(原属性) is not dict:
            原属性={}
        属性,样式=类.读元素属性(原属性)
        构造器=元素构造器表[标] if 标 in 元素构造器表 else span
        子=类.描述视图(节点['children'] if 'children' in 节点 else None)
        return 构造器(属性,*子,样式=样式)

    @staticmethod
    def 读元素属性(原属性:dict)->tuple:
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

    @classmethod
    def 描述部件(类,节点:dict,名:object)->list:
        '交给各自组件的纯描述函数，返回 None 时丢弃'
        属性=节点.get('props')
        if type(属性) is not dict:
            属性={}
        if 名=='代码块':
            描述=代码块视图(代码块规格.从份额(属性))
        elif 名=='结构化块':
            描述=结构化块视图(结构化块规格.从份额(属性))
        else:
            return []
        if 描述 is None:
            return []
        return [描述]


class 视口高亮:
    '一张页面一个观察器和一张待激活表。多页并存时各用各的，不共用同一份全局'
    _页表=弱引用键字典()

    @classmethod
    def 页状态(类,窗口:JavaScript对象)->dict:
        '这一页的观察器和待激活表。第一次要的时候建'
        已有=类._页表.get(窗口)
        if 已有 is None:
            已有={'观察':None,'激活表':{}}
            类._页表[窗口]=已有
        return 已有

    @classmethod
    def 观察器(类,窗口:JavaScript对象)->object|None:
        '这一页一份。相交过一次就不再观察'
        状态=类.页状态(窗口)
        if 状态['观察'] is not None:
            return 状态['观察']

        def 回调(记录:JavaScript对象,观察者:JavaScript对象|None=None):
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
        状态['观察']=页面样式工具.开交叉观察(窗口,回调)
        return 状态['观察']

    @classmethod
    def 使用(类,元素:JavaScript对象|None,语言:object,激活:可调用)->可调用:
        '支持的语言第一次进视口才激活。没有 IntersectionObserver 就立刻激活。返回拆除函数'
        if not 语言登记.支持高亮(语言):
            return 类.空拆
        if 元素 is None:
            return 类.空拆
        窗口=元素.ownerDocument.defaultView
        if 窗口 is None:
            raise 基础界面错误('视口高亮的元素没有页面')
        状态=类.页状态(窗口)
        器=类.观察器(窗口)
        if 器 is None:
            激活()
            return 类.空拆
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

    @staticmethod
    def 空拆()->可调用:
        '不需要观察时的空拆除器，调用方会把它当函数调用'
        return lambda: None

