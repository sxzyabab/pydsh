'官方插件页与组合包一行自己的页'
from __future__ import annotations
lazy from pywebbridge.元素 import button,code,div,h3,p,section,span
lazy from ..ui_基础界面组件 import 插件画稿默认
lazy from ..ui_基础界面组件 import 描边图标集
lazy from .常量 import 卡片画稿尺寸,条目画稿类,样式模块
lazy from .构件 import 图标工具,画稿座
lazy from .配置账本 import 配置账本键
lazy from .骨架 import 标题行
lazy from .画稿与预览 import 包画稿,元数据错误

__all__=[
    '详情动作区','详情主区','详情区','详情分区','详情配置区','详情说明','详情标题','详情顶',
    '条目详情','行详情',
]


class 详情动作区(div):
    '详情页右上角的动作区，内容由槽位给'
    def __init__(自身,*子节点:object):
        super().__init__({'data-dsh-css':样式模块,'class':'detailActions'},*子节点)


class 详情主区(div):
    '详情页的标题与说明区'
    def __init__(自身,*子节点:object):
        super().__init__({'data-dsh-css':样式模块,'class':'detailMain'},*子节点)


class 详情区(div):
    '详情页底部的配置与贡献分区'
    def __init__(自身,*子节点:object,配置:bool=False):
        属性={'data-dsh-css':样式模块,'class':'detailSections'}
        if 配置:
            属性['data-plugin-config']=''
        super().__init__(属性,*子节点)


class 详情分区(section):
    '详情页里的一个 detailSection 分区'
    def __init__(自身,*子节点:object,额外:dict|None=None):
        属性={'data-dsh-css':样式模块,'class':'detailSection'}
        if 额外 is not None:
            属性.update(额外)
        super().__init__(属性,*子节点)


class 详情配置区(section):
    '详情页里的一个配置分区'
    def __init__(自身,*子节点:object):
        super().__init__({'data-dsh-css':样式模块,'class':'detailSection','data-plugin-config':''},*子节点)


class 详情说明(p):
    '详情页的一段说明'
    def __init__(自身,*子节点:object):
        super().__init__({'data-dsh-css':样式模块,'class':'detailDesc'},*子节点)


class 详情标题(h3):
    '详情页的标题'
    def __init__(自身,文本:str):
        super().__init__({'data-dsh-css':样式模块,'class':'detailTitle'},文本)


class 详情顶(div):
    '每页共有的顶：返回屑、图标和动作'

    def __init__(自身,属性:dict):
        '返回按钮的点击回调随建树一次挂好'
        # 顶栏左边是返回屑
        def 返回(事件:object=None):
            '回到上一层'
            回调=属性.get('onBack')
            if 回调 is not None:
                回调()

        屑子=[]
        标=图标工具.画(描边图标集.下箭头,14,类名='crumbIcon',隐藏=True,模块=True)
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

    def __init__(自身,属性:dict):
        '屑、动作、说明、表单和贡献分区。槽位节点直接进描述'
        条目=属性['item']
        主体={'kind':'item','id':条目.标识}
        类=条目画稿类.get(条目.标识,插件画稿默认)
        顶=详情顶({
            'crumbLabel':'返回插件','crumbText':'插件',
            'onBack':属性.get('onBack'),
            'icon':类(卡片画稿尺寸),
            'actions':详情动作区(属性['renderSlot']('plugins.detail.actions',{'subject':主体})),
        })
        行=标题行(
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

    def __init__(自身,属性:dict):
        '技术名留在标题旁边，表单来自这一行的登记'
        组合包=属性['pkg']
        行=属性['row']
        包文=组合包.展示(属性['resolveText'])
        行文=行.展示(属性['resolveText'])
        键=配置账本键.行配置键(组合包.名称,行.行标识)
        主体={'kind':'row','pkg':组合包.成引用(),'row':行.成引用()}
        # 顶栏用返回屑和这一行的图标
        顶=详情顶({
            'crumbLabel':f"返回 {包文.标题}",
            'crumbText':包文.标题,
            'onBack':属性.get('onBack'),
            'icon':包画稿({
                'src':行.元.图标 if 行.元 is not None else None,
                'row':True,'size':卡片画稿尺寸,
            }),
            'actions':详情动作区(属性['renderSlot']('plugins.detail.actions',{'subject':主体})),
        })
        标题区域=标题行(
            详情标题(行文.标题),
            属性['renderSlot']('plugins.detail.badge',{'subject':主体}),
        )
        # 标题下补技术名、模块名和说明
        主子=[标题区域]
        if 行文.标题!=行.行标识:
            主子.append(p({'class':'detailName','data-dsh-css':样式模块},code({},行.行标识)))
        主子.append(p({'class':'detailName','data-dsh-css':样式模块},code({},行.模块名)))
        if 行文.说明 is not None:
            主子.append(详情说明(行文.说明))
        else:
            主子.append(详情说明(
                属性['renderSlot']('plugins.row.config',{'view':'summary'},{'entryKey':键}),
            ))
        # 元数据出错先挂错误，再挂配置区
        子=[顶,详情主区(*主子)]
        错=None if 行.元 is None else 行.元.错误
        if 错 is not None:
            子.append(元数据错误(错))
        子.append(详情区(
            属性['renderSlot']('plugins.row.config',{'view':'page','form':属性.get('form')},{'entryKey':键}),
            属性['renderSlot']('plugins.detail.section',{'subject':主体}),
            配置=True,
        ))
        super().__init__({'class':'detail','data-dsh-css':样式模块,'data-plugin-row-detail':键},*子)
