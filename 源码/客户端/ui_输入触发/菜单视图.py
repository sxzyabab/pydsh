'触发候选菜单。打开时画在输入叠层里，关闭时只留一个不占布局的空壳'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from pywebbridge.元素 import button,div,kbd,nav,span
lazy from ..ui_基础界面组件 import 描边图标工具
lazy from ..ui_基础界面组件 import 权限画稿
lazy from ..ui_基础界面组件 import 摆位规格,锚名工具
lazy from ..ui_基础界面组件 import 组件
lazy from .控制器 import 变化事件
lazy from .样式_菜单视图 import 样式模块,所有样式

__all__=['菜单视图','所有样式']

设计高度=400#两行标题加八行内建命令的高度
组标题=frozendict({
    'command':'指令',
    'skill':'技能',
    'subagent':'子智能体',
})


def 选项标识(来源:str,下标:int)->str:
    '一行的 DOM id，给 aria-activedescendant 用'
    return 'dsh-slash-option-'+来源+'-'+str(下标)


def 右箭头(尺寸:int)->object:
    '右向一像素描边箭头'
    return 描边图标工具.描边图标({'size':尺寸},'0 0 16 16',['M6 12L9.29289 8.70711C9.68342 8.31658 9.68342 7.68342 9.29289 7.29289L6 4'],14)


class 菜单视图(组件):
    '候选菜单。关闭时留空壳，打开时按名册画组和行。气泡按 CSS 锚点贴住输入叠层顶沿'
    __样式表__=所有样式
    必需份额=('控制器',)
    __监听事件__=(变化事件,)

    def __init__(自身,属性:dict|None=None,**关键字参数:object):
        '只存份额与一个锚名。锚条与气泡写同一个字符串，锚名跨轮不变'
        合并=dict(属性 if 属性 is not None else {})
        合并.update(关键字参数)
        super().__init__(合并)
        自身.锚名=锚名工具.新锚名('斜杠菜单')

    def 读态(自身)->tuple:
        '控制器上的菜单现状与页眉。没打开时菜单是 None'
        控制器=自身.属性['控制器']
        菜单状态=控制器.菜单
        if isinstance(菜单状态,dict) is not True or 菜单状态.get('open') is not True:
            return None,{}
        屑表=控制器.页眉
        return 菜单状态,屑表 if isinstance(屑表,dict) else {}

    ################################ 描述 ################################

    def 渲染(自身)->object:
        '不占布局的外壳。锚条一直留着，菜单打开时气泡贴它上沿长出去'
        菜单状态,屑表=自身.读态()
        锚条=div({'data-dsh-css':样式模块,'aria-hidden':'true'},
            样式={'锚点名称':自身.锚名,'高度':0,'宽度':'100%'})
        壳={'data-dsh-css':样式模块,'style':'display:contents'}
        if 菜单状态 is None:
            return div(壳,锚条)
        气泡样式=摆位规格(锚点侧='top',间隙=4,边距=12,最大高度=设计高度).定位样式(自身.锚名)
        气泡样式['width']='anchor-size(width)'
        return div(壳,锚条,div({
            'class':'menu',
            'data-dsh-css':样式模块,
            'data-menu-material':'translucent',
            'data-trigger-menu':'',
            'role':'presentation',
        },*自身.画开(菜单状态,屑表),样式=气泡样式))

    def 画开(自身,菜单状态:dict,屑表:dict)->list:
        '面包屑、组标题与候选行，全部是描述'
        子列=[]
        子列.extend(自身.画面包屑(菜单状态,屑表))
        子列.extend(自身.画分组(菜单状态))
        return 子列

    def 画面包屑(自身,菜单状态:dict,屑表:dict)->list:
        '每一源一段面包屑。没有页眉的源不画'
        列=[]
        for 组 in 菜单状态.get('groups') or []:
            轨迹=屑表.get(组['source'])
            if 轨迹 is None:
                continue
            子=[]
            序=0
            while 序<len(轨迹):
                屑=轨迹[序]
                if 序>0:
                    子.append(span({
                        'class':'crumbSeparator',
                        'data-dsh-css':样式模块,
                        'aria-hidden':'true',
                    },右箭头(14)))
                当前节=屑.get('current') is True
                钮属性={
                    'type':'button',
                    'class':'crumb crumbCurrent' if 当前节 else 'crumb',
                    'data-dsh-css':样式模块,
                    'data-source':组['source'],
                    'data-index':str(序),
                }
                if 当前节:
                    钮属性['aria-current']='location'
                    钮属性['disabled']=True
                else:
                    钮属性['鼠标按下时']=自身.计算按下屑回调(组['source'],序)
                子.append(button(钮属性,屑['label']))
                序+=1
            列.append(nav({
                'class':'crumbs',
                'data-dsh-css':样式模块,
                'aria-label':'目录导航',
            },*子))
        return 列

    def 画分组(自身,菜单状态:dict)->list:
        '组标题、加载骨架与候选行。视口自己是一列'
        视口子=[]
        高亮=菜单状态.get('highlight')
        活动源=高亮.高亮源 if 高亮 is not None else None
        活动下标=高亮.下标 if 高亮 is not None else None
        for 组 in 菜单状态.get('groups') or []:
            if 组['status']=='ready' and len(组['items'])==0:
                continue
            有分段=False
            for 候 in 组['items']:
                if 候.get('section') is not None:
                    有分段=True
                    break
            if 组.get('showGroupTitle') is not False and 有分段 is not True:
                源名=组['source']
                视口子.append(div({
                    'class':'groupTitle',
                    'data-dsh-css':样式模块,
                    'role':'presentation',
                    'data-source':源名,
                },组标题[源名] if 源名 in 组标题 else 源名))
            if 组['status']=='pending' and len(组['items'])==0:
                视口子.extend(自身.计算骨架(组['source']))
                continue
            序号=0
            while 序号<len(组['items']):
                项=组['items'][序号]
                上一=None
                if 序号>0:
                    上一=组['items'][序号-1].get('section')
                if 项.get('section') is not None and 项['section']!=上一:
                    视口子.append(div({
                        'class':'sectionTitle',
                        'data-dsh-css':样式模块,
                        'role':'presentation',
                    },项['section']))
                活动=活动源==组['source'] and 活动下标==序号
                视口子.append(自身.画项(组['source'],序号,项,活动))
                序号+=1
        视口属性={
            'class':'viewport',
            'data-dsh-css':样式模块,
            'role':'listbox',
            'aria-label':'触发候选建议',
        }
        if 高亮 is not None:
            视口属性['aria-activedescendant']=选项标识(高亮.高亮源,高亮.下标)
        return [div(视口属性,*视口子)]

    def 计算骨架(自身,来源:str)->list:
        '加载中的两行灰条。来源只写进锚点属性'
        return [
            div({
                'role':'status',
                'aria-label':'正在加载…',
                'data-source':来源,
            },
                div(
                    {'class':'skeletonRow','data-dsh-css':样式模块},
                    span({'class':'skeletonBar','data-dsh-css':样式模块},样式={'width':'32%'}),
                ),
                div(
                    {'class':'skeletonRow','data-dsh-css':样式模块},
                    span({'class':'skeletonBar','data-dsh-css':样式模块},样式={'width':'48%'}),
                ),
            ),
        ]

    def 画项(自身,来源:str,序号:int,项:dict,活动:bool)->object:
        '一行候选。图标在左，名字、别名与说明接在后面'
        行子=[]
        图标=项.get('icon')
        if 图标 is not None:
            图=None
            if isinstance(图标,str):
                图=权限画稿.引用({'kind':图标,'size':14})
            elif callable(图标):
                图=图标({'size':14})
            if 图 is not None:
                行子.append(span({
                    'class':'itemIcon',
                    'data-dsh-css':样式模块,
                    'aria-hidden':'true',
                },图))
        名字=项['name']
        标签=项.get('label') if 项.get('label') is not None else None
        行子.append(span({
            'class':'itemName',
            'data-dsh-css':样式模块,
        },名字 if 标签 is None else 标签))
        if 标签 is not None and 标签.lower()!=名字.lower():
            行子.append(span({
                'class':'itemAlias',
                'data-dsh-css':样式模块,
            },名字))
        if 项.get('description') is not None:
            行子.append(span({
                'class':'itemDescription',
                'data-dsh-css':样式模块,
            },项['description']))
        if 项.get('drill') is True:
            行子.append(span({
                'class':'trailing',
                'data-dsh-css':样式模块,
            },
                span({
                    'class':'drillHintText',
                    'data-dsh-css':样式模块,
                    'aria-hidden':'true',
                },'进入目录'),
                kbd({
                    'class':'drillHint',
                    'data-dsh-css':样式模块,
                    'aria-hidden':'true',
                },'Tab'),
                span({
                    'class':'drill',
                    'data-dsh-css':样式模块,
                    'role':'button',
                    'aria-label':'进入目录',
                    '鼠标按下时':自身.计算按下下钻回调(来源,序号),
                },右箭头(12)),
            ))
        钮属性={
            'id':选项标识(来源,序号),
            'type':'button',
            'role':'option',
            'class':'item active' if 活动 else 'item',
            'data-dsh-css':样式模块,
            'aria-selected':'true' if 活动 else 'false',
            'data-source':来源,
            'data-index':str(序号),
            '鼠标按下时':自身.计算按下选项回调(来源,序号),
        }
        if 活动 is not True:
            钮属性['鼠标移动时']=自身.计算移到选项回调(来源,序号)
        return button(钮属性,*行子)

    ################################ 回调工厂 ################################

    def 计算按下选项回调(自身,来源:str,下标:int)->可调用:
        '按下候选项。焦点留在编写器'
        def 按下(事件:object|None=None):
            if 事件 is not None:
                事件.preventDefault()
            自身.属性['onPick'](来源,下标)
        return 按下

    def 计算移到选项回调(自身,来源:str,下标:int)->可调用:
        '指针移动时把高亮停到这一行'
        def 移到(事件:object|None=None):
            自身.属性['onHover'](来源,下标)
        return 移到

    def 计算按下下钻回调(自身,来源:str,下标:int)->可调用:
        '按下箭头只下钻，不落定这一行'
        def 按下(事件:object|None=None):
            if 事件 is not None:
                事件.preventDefault()
                事件.stopPropagation()
            自身.属性['onPick'](来源,下标,'drill')
        return 按下

    def 计算按下屑回调(自身,来源:str,下标:int)->可调用:
        '按下面包屑，走下钻'
        def 按下(事件:object|None=None):
            if 事件 is not None:
                事件.preventDefault()
            自身.属性['onCrumb'](来源,下标)
        return 按下
