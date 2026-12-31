'可搜索的目录树。只有一个子目录的路径会合并'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,input
lazy from ....客户端.ui_基础界面组件 import 组件
lazy from .文件树 import 建立变更文件树,筛选文件树
lazy from .文件标签 import 文件标签
lazy from ..样式_变更文件 import 所有样式,样式模块

__all__=['变更文件']


class 树行(button):
    '目录树的一行。目录行与文件行共用'
    def __init__(自身,类名:str,缩进:str,子节点:tuple|list,按下:可调用):
        '子节点是文件名或标签，缩进按层给'
        super().__init__({
            'data-dsh-css':样式模块,'class':类名,'type':'button',
            '被点击时':按下,
        },*子节点,样式={'padding-left':缩进})


class 变更文件(组件):
    '搜索、折叠，以及点击_文件'
    __样式表__=所有样式

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只记份额与搜索、折叠状态'
        合并=dict(属性 or {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.查询=''
        自身.折叠=set()

    def 取文件表(自身)->list:
        '份额里的文件表'
        return 自身.属性.get('files') or []

    def 输入变了(自身,事件:object|None=None):
        '按当前字筛选。字是用户刚打的，只在页面上'
        自身.查询=事件.target.value
        自身.刷新()

    def 点击_目录(自身,路径:str):
        '折叠或展开这一层'
        if 路径 in 自身.折叠:
            自身.折叠.discard(路径)
        else:
            自身.折叠.add(路径)
        自身.刷新()

    def 点击_文件(自身,路径:str):
        '选中这个文件'
        选择=自身.属性.get('onSelect')
        if callable(选择):
            选择(路径)

    def 子组件(自身)->tuple:
        '每个文件一个标签'
        项=[]
        for 文件 in 自身.取文件表():
            项.append(('标签:'+文件['path'],文件标签,{
                'path':文件['path'],
                'previousPath':文件.get('previousPath'),
            }))
        return tuple(项)

    def 行描述(自身,节点表:list,缩进层:int)->list:
        '目录可折叠，文件点击交给调用方。返回这一层的按钮'
        行=[]
        缩进=str(0.8+缩进层*1.2)+'em'
        for 节点 in 节点表:
            路径=节点['path']
            if 节点['kind']=='directory':
                已折叠=路径 in 自身.折叠
                类名='row collapsed' if 已折叠 else 'row'

                def 点击_目录(事件:object|None=None,钉路径:str=路径):
                    '折叠或展开这一层'
                    自身.点击_目录(钉路径)

                行.append(树行(类名,缩进,(节点['name'],),点击_目录))
                if not 已折叠:
                    行.extend(自身.行描述(节点['children'],缩进层+1))
                continue
            选中=自身.属性.get('selected')==路径
            类名='row selected' if 选中 else 'row'

            def 点击_文件(事件:object|None=None,钉路径:str=路径):
                '选中这个文件'
                自身.点击_文件(钉路径)

            坑=自身.取坑('标签:'+路径)
            钮子=() if 坑 is None else (坑,)
            行.append(树行(类名,缩进,钮子,点击_文件))
        return 行

    def 渲染(自身)->object:
        '搜索框在上，筛选后的行在下'
        搜索区=div(
            {'data-dsh-css':样式模块,'class':'search'},
            div(
                {'data-dsh-css':样式模块,'class':'searchInput'},
                input({
                    'value':自身.查询,
                    'placeholder':'筛选文件…',
                    '输入中时':自身.输入变了,
                }),
            ),
        )
        筛选树=筛选文件树(建立变更文件树(自身.取文件表()),自身.查询)
        if len(筛选树)==0:
            行区=div({'data-dsh-css':样式模块,'class':'empty'},'没有匹配的文件')
        else:
            行区=div({'data-dsh-css':样式模块,'class':'rows'},*自身.行描述(筛选树,0))
        return div({'data-dsh-css':样式模块,'class':'root'},搜索区,行区)
