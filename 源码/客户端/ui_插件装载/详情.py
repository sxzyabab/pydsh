'官方插件页与组合包一行自己的页'
from pywebbridge.元素 import button,code,div,h3,p,section,span
from ..ui_基础界面组件 import 插件画稿默认
from ..ui_基础界面组件 import 图标下箭头描边常规
from .常量 import 卡片画稿尺寸,条目画稿类,样式模块
from .构件 import 画图标,画稿座
from .呈现 import 包展示信息,行展示信息
from .配置账本 import 行配置键
from .骨架 import 题行
from .画稿与预览 import 包画稿,元数据错误

__all__=['行引用','包引用','题行','详情动作区','详情主区','详情区','详情分区','详情配置区','详情说明','详情标题','详情顶','条目详情','行详情']


class 详情动作区(div):
    '详情页右上角的动作区，内容由槽位给'
    def __init__(自身,*子节点):
        super().__init__({'data-dsh-css':样式模块,'class':'detailActions'},*子节点)

class 详情主区(div):
    '详情页的标题与说明区'
    def __init__(自身,*子节点):
        super().__init__({'data-dsh-css':样式模块,'class':'detailMain'},*子节点)

class 详情区(div):
    '详情页底部的配置与贡献分区'
    def __init__(自身,*子节点,配置=False):
        属性={'data-dsh-css':样式模块,'class':'detailSections'}
        if 配置:
            属性['data-plugin-config']=''
        super().__init__(属性,*子节点)

class 详情分区(section):
    '详情页里的一个 detailSection 分区'
    def __init__(自身,*子节点,额外=None):
        属性={'data-dsh-css':样式模块,'class':'detailSection'}
        if 额外 is not None:
            属性.update(额外)
        super().__init__(属性,*子节点)

class 详情配置区(section):
    '详情页里的一个配置分区'
    def __init__(自身,*子节点):
        super().__init__({'data-dsh-css':样式模块,'class':'detailSection','data-plugin-config':''},*子节点)

class 详情说明(p):
    '详情页的一段说明'
    def __init__(自身,*子节点):
        super().__init__({'data-dsh-css':样式模块,'class':'detailDesc'},*子节点)

class 详情标题(h3):
    '详情页的标题'
    def __init__(自身,文本):
        super().__init__({'data-dsh-css':样式模块,'class':'detailTitle'},文本)


def 行引用(行):
    '详情槽看到的一行'
    return {'rowId':行['rowId'],'moduleName':行['moduleName'],'enabled':行['enabled']}


def 包引用(包):
    '详情槽看到的一个组合包'
    引用={
        'name':包['name'],
        'installed':包['installed'],
        'availability':包['availability'],
        'official':包['official'],
        'enabled':包['enabled'],
        'rows':[行引用(行) for 行 in 包['rows']],
    }
    if 包.get('version') is not None:
        引用['version']=包['version']
    return 引用


class 详情顶(div):
    '每页共有的顶：返回屑、图标和动作'

    def __init__(自身,属性):
        '返回按钮的点击回调随建树一次挂好'
        # 顶栏左边是返回屑
        def 返回(事件=None):
            '回到上一层'
            回调=属性.get('onBack')
            if 回调 is not None:
                回调()
        屑子=[]
        标=画图标(图标下箭头描边常规,14,类名='crumbIcon',隐藏=True,模块=True)
        if 标 is not None:
            屑子.append(标)
        屑子.append(span({},属性.get('crumbText') or ''))
        屑=button({
            'type':'button',
            'class':'crumb',
            'data-dsh-css':样式模块,
            'aria-label':属性.get('crumbLabel') or '',
            '被点击时':返回,
        },*屑子)
        # 右边放图标座，有动作就挂上
        头子=[]
        图标=属性.get('icon')
        if 图标 is None:
            头子.append(画稿座())
        else:
            头子.append(画稿座(图标))
        动作=属性.get('actions')
        if 动作 is not None:
            头子.append(动作)
        super().__init__(
            {'class':'detailTop','data-dsh-css':样式模块,'data-window-drag':''},
            屑,div({'data-dsh-css':样式模块,'class':'detailHead'},*头子),
        )


class 条目详情(div):
    '官方插件自己的页'

    def __init__(自身,属性):
        '屑、动作、说明、表单和贡献分区。槽位节点直接进描述'
        条目=属性['item']
        主体={'kind':'item','id':条目.标识}
        类=条目画稿类.get(条目.标识,插件画稿默认)
        顶=详情顶({
            '页面':属性['页面'],
            'crumbLabel':'返回插件','crumbText':'插件',
            'onBack':属性.get('onBack'),
            'icon':类(卡片画稿尺寸),
            'actions':详情动作区(属性['renderSlot']('plugins.detail.actions',{'subject':主体})),
        })
        行=题行(
            详情标题(条目.标签),
            属性['renderSlot']('plugins.detail.badge',{'subject':主体}),
        )
        述=详情说明(属性['renderSlot']('plugins.item',{'view':'summary'},{'only':条目.标识}))
        配置=详情配置区(
            属性['renderSlot']('plugins.item',{'view':'page','form':属性.get('form')},{'only':条目.标识}),
        )
        区=详情区(
            配置,
            属性['renderSlot']('plugins.detail.section',{'subject':主体}),
        )
        super().__init__(
            {'class':'detail','data-dsh-css':样式模块,'data-plugin-item-detail':条目.标识},
            顶,详情主区(行,述),区,
        )


class 行详情(div):
    '一行自己的配置页'

    def __init__(自身,属性):
        '技术名留在标题旁边，表单来自这一行的登记'
        # 顶栏用返回屑和这一行的图标
        组合包=属性['pkg']
        行=属性['row']
        包文=包展示信息(组合包,属性['resolveText'])
        行文=行展示信息(行,属性['resolveText'])
        键=行配置键(组合包['name'],行['rowId'])
        主体={'kind':'row','pkg':包引用(组合包),'row':行引用(行)}
        顶=详情顶({
            '页面':属性['页面'],
            'crumbLabel':f"返回 {包文['title']}",
            'crumbText':包文['title'],
            'onBack':属性.get('onBack'),
            'icon':包画稿({
                '页面':属性['页面'],
                'src':None if 行.get('meta') is None else 行['meta'].get('icon'),
                'row':True,'size':卡片画稿尺寸,'重画':属性.get('重画'),
            }),
            'actions':详情动作区(属性['renderSlot']('plugins.detail.actions',{'subject':主体})),
        })
        标题行=题行(
            详情标题(行文['title']),
            属性['renderSlot']('plugins.detail.badge',{'subject':主体}),
        )
        # 标题下补技术名、模块名和说明
        主子=[标题行]
        if 行文['title']!=行['rowId']:
            主子.append(p({'class':'detailName','data-dsh-css':样式模块},code({},行['rowId'])))
        主子.append(p({'class':'detailName','data-dsh-css':样式模块},code({},行['moduleName'])))
        if 行文.get('description') is not None:
            主子.append(详情说明(行文['description']))
        else:
            主子.append(详情说明(
                属性['renderSlot']('plugins.row.config',{'view':'summary'},{'entryKey':键}),
            ))
        # 元数据出错先挂错误，再挂配置区
        子=[顶,详情主区(*主子)]
        错=None if 行.get('meta') is None else 行['meta'].get('error')
        if 错 is not None:
            子.append(元数据错误(错))
        子.append(详情区(
            属性['renderSlot']('plugins.row.config',{'view':'page','form':属性.get('form')},{'entryKey':键}),
            属性['renderSlot']('plugins.detail.section',{'subject':主体}),
            配置=True,
        ))
        super().__init__({'class':'detail','data-dsh-css':样式模块,'data-plugin-row-detail':键},*子)
