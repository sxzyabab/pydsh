'JSON 详情和运行时对象共用的一层展开。已登记的对象可以跳过去'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy import json
lazy from pywebbridge.元素 import button,details,li,span,summary,ul
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from ..样式_检查器 import 样式模块,所有样式
lazy from .对象值 import 检查器对象值
lazy from .会话日志.模型 import 日志模型变了
lazy from .聊天节点.模型 import 聊天模型变了

__all__=['检查器json树','检查器对象树']

页大小=50#运行时对象每次多显示的字段数


class 弱化文字(span):
    '灰色的说明文字。空槽、取值器、循环与折叠标签共用'
    def __init__(自身,文本:str):
        '颜色由 objectMuted 规则给'
        super().__init__({'data-dsh-css':样式模块,'class':'objectMuted'},文本)


class 对象引用钮(button):
    '跳到另一个已登记对象的链接按钮'
    def __init__(自身,文本:str,按下:可调用):
        '文本带箭头与对象身份，动作由调用方给'
        super().__init__({
            'data-dsh-css':样式模块,
            'class':'objectReference',
            'type':'button',
            '被点击时':按下,
        },文本)


class 详情树(组件):
    '一层层展开的详情树。展开状态按路径记在实例上，刷新不丢'
    __样式表__=所有样式
    默认全开=False

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存展开覆盖与每层的显示上限'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.覆盖={}#路径到是否展开
        自身.上限={}#路径到已显示的字段数

    def 渲染(自身)->object:
        '从根分支画起，标题固定为 $'
        return ul({'class':'objectTree','data-dsh-css':样式模块},
            自身.分支描述('$','$',自身.取值(),(),True,False,False))

    def 取值(自身)->object:
        '子类给出根值。默认直接用份额里的 value'
        return 自身.属性.get('value')

    def 导航(自身)->object:
        '子类给出对象导航。JSON 树没有导航'
        return None

    def 是否展开(自身,路径:str,根:bool)->bool:
        '根默认开。其余按覆盖表，没覆盖就用这个树的默认'
        if 路径 in 自身.覆盖:
            return 自身.覆盖[路径]
        return 根 or 自身.默认全开

    def 上限值(自身,路径:str)->int|float:
        '这一层最多显示多少项。JSON 不分页，对象树一页一页加'
        已给=自身.上限.get(路径)
        if 已给 is not None:
            return 已给
        if 自身.默认全开:
            return float('inf')
        return 页大小

    def 切换(自身,事件:object,路径:str,根:bool):
        '跟着 details 的开合记下这一层'
        新值=事件.currentTarget.open is True
        if 新值==自身.是否展开(路径,根):
            return
        自身.覆盖[路径]=新值
        自身.状态变了()
        自身.刷新()

    def 状态变了(自身):
        '展开状态变了。需要规格令牌的子类在这里换令牌'
        return None

    def 分支描述(自身,字段名:str,原值:object,路径:str,祖先:tuple,根:bool,取值器:object,空槽:object)->object:
        '画出字段名、链接或子列表。读取失败停在这一行'
        导航=自身.导航()
        是json=导航 is None
        行子=[]
        行属性={}
        字段=span({'data-dsh-css':样式模块,'class':'objectField'},字段名+': ')
        try:
            引用=None
            if not 根 and 原值 is not None and not isinstance(原值,(str,int,float,bool)) and 导航 is not None:
                引用=导航['reference'](原值)
            循环=None
            if 原值 is not None and not isinstance(原值,(str,int,float,bool)):
                #祖先存对象本身而不是 id：对象被回收后 id 会复用，换一张树就可能认错祖先
                for 祖先项 in 祖先:
                    if 祖先项[0] is 原值:
                        循环=祖先项[1]
                        break
            内联=引用 is None or 引用.get('kind')=='nodeData'
            显示=None
            if 内联 and 循环 is None and not 取值器:
                显示=检查器对象值(原值)
            条目=[]
            展开=自身.是否展开(路径,根)
            if 展开 and 显示 is not None and 显示.可展开:
                上限=自身.上限值(路径)
                for 一项 in 显示.条目():
                    if 是json and 一项.get('properties'):
                        continue
                    条目.append(一项)
                    if len(条目)>上限:
                        break
            内容={'reference':引用,'circular':循环,'display':显示,'entries':条目,'error':None}
        except Exception as 错误:
            内容={'error':str(错误)}
        if 内容.get('error') is not None:
            行属性['role']='alert'
            行子.append(字段)
            行子.append(内容['error'])
        elif 空槽 is True:
            行子.append(字段)
            行子.append(弱化文字('[空槽]'))
        elif 取值器 is True:
            行子.append(字段)
            行子.append(弱化文字('[Getter / Setter，未执行]'))
        else:
            引用=内容.get('reference')
            链接=None
            if 引用 is not None and 导航 is not None:
                def 点击_链接(事件:object,前往:可调用=导航['navigate'],引用值:dict=引用):
                    '跳到这个对象，不展开这一行'
                    事件.preventDefault()
                    事件.stopPropagation()
                    前往(引用值)
                种类=引用.get('kind')
                if 种类=='node':
                    种类文='Node'
                elif 种类=='nodeData':
                    种类文='Node Data'
                elif 种类=='group':
                    种类文='Group'
                elif 种类=='groupData':
                    种类文='Group Data'
                elif 种类=='turn':
                    种类文='Turn'
                elif 种类=='turnData':
                    种类文='Turn Data'
                elif 种类=='step':
                    种类文='Step'
                elif 种类=='stepData':
                    种类文='Step Data'
                else:
                    种类文=种类 or ''
                链接=对象引用钮(
                    '↗ '+种类文+' · '+str(引用.get('identity')),
                    点击_链接,
                )
            if 引用 is not None and (引用.get('kind')!='nodeData' or 内容.get('circular') is not None):
                行子.append(字段)
                if 链接 is not None:
                    行子.append(链接)
            elif 内容.get('circular') is not None:
                行子.append(字段)
                行子.append(弱化文字('↩ '+str(内容['circular'])))
            else:
                显示=内容.get('display')
                if 显示 is None or not 显示.可展开:
                    行子.append(字段)
                    行子.append(span(
                        {'data-dsh-css':样式模块,'class':'objectValue'},
                        '' if 显示 is None else 显示.标签,
                    ))
                else:
                    def 切换这一层(事件:object,分层路径:str=路径,本层根:bool=根):
                        '记下这一层是开还是合，子项会在下一轮建出来'
                        自身.切换(事件,分层路径,本层根)
                    摘要子=[字段]
                    if 链接 is not None:
                        摘要子.append(链接)
                        摘要子.append(' ')
                    摘要子.append(弱化文字(显示.标签))
                    细节子=[summary({},*摘要子)]
                    if 自身.是否展开(路径,根):
                        列表子=[]
                        下一代=祖先
                        if 原值 is not None and not isinstance(原值,(str,int,float,bool)):
                            下一代=祖先+((原值,路径),)
                        可见=内容['entries']
                        上限=自身.上限值(路径)
                        if 上限!=float('inf'):
                            可见=可见[:上限]
                        for 一项 in 可见:
                            子名='其他属性' if 一项.get('properties') else 一项.get('name')
                            子路径=路径 if 一项.get('properties') else 路径+'.'+str(一项.get('name'))
                            列表子.append(自身.分支描述(
                                子名,一项.get('value'),子路径,下一代,
                                False,一项.get('accessor'),一项.get('absent')))
                        if len(内容['entries'])==0:
                            列表子.append(li({'data-dsh-css':样式模块,'class':'objectMuted'},'空'))
                        if 上限!=float('inf') and len(内容['entries'])>上限:
                            def 更多点(事件:object,分层路径:str=路径):
                                '再显示一页'
                                原来=自身.上限值(分层路径)
                                自身.上限[分层路径]=原来+页大小
                                自身.状态变了()
                                自身.刷新()
                            更多=对象引用钮('显示更多',更多点)
                            列表子.append(li({},更多))
                        细节子.append(ul({},*列表子))
                    细节子属性={'open':True} if 自身.是否展开(路径,根) else {}
                    细节子属性['被切换时']=切换这一层
                    行子.append(details(细节子属性,*细节子))
        return li(行属性,*行子)


class 检查器json树(详情树):
    '序列化成功的 JSON。容器一开始都展开，没有对象链接'
    默认全开=True

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '解析结果跟着文本走'
        super().__init__(属性,**关键字参数)
        自身.文本=None
        自身.解析值=None

    def 取值(自身)->object:
        '文本变了就重新解析，旧的展开与分页作废'
        文本=自身.属性.get('text') or ''
        if 文本!=自身.文本:
            自身.文本=文本
            自身.解析值=None if 文本=='' else json.loads(文本)
            自身.覆盖={}
            自身.上限={}
        return 自身.解析值


class 检查器对象树(详情树):
    '根和嵌套的节点数据就地展开，其他已登记对象只做链接'
    默认全开=False
    __监听事件__=(日志模型变了,聊天模型变了)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存份额，展开覆盖由基类管'
        super().__init__(属性,**关键字参数)

    def 导航(自身)->object:
        '对象导航由表格给'
        return 自身.属性.get('navigation')
