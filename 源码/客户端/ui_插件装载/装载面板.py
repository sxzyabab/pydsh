'装载页的渲染混入：整页描述、页头、分组与卡片'
from __future__ import annotations
lazy from collections.abc import Callable as 可调用
lazy from typing import TYPE_CHECKING as 仅类型检查
lazy from pywebbridge.元素 import button,div,h1,h3,header,p,section,span,ul,元素
lazy from ..ui_基础界面组件 import (
    描边图标集,
    具名图标,
)
lazy from ..ui_基础界面组件 import 按钮
lazy from ..ui_基础界面组件 import 状态点标记
lazy from ...工具.线程调度 import 线程调度器
lazy from .常量 import 样式模块,高亮毫秒
lazy from .骨架 import 列表骨架
lazy from .卡片 import 包卡片,条目卡片
lazy from .详情 import 行详情,条目详情
lazy from .装载控制规格 import 装载页规格
lazy from .装载存储 import 组合包视图
if 仅类型检查:
    from .装载存储 import 组合包快照


class 装载面板渲染:
    '装载页的渲染混入：整页描述、页头、分组与卡片'

    def 渲染(自身)->元素:
        '按这一轮的版面摆出整页。子组件的坑直接进描述'
        # 首次进页才读 Host，之后靠广播补变更
        自身.规格=装载页规格.从份额(自身.属性)
        if 自身.已确保 is not True:
            自身.已确保=True
            自身.规格.确保读取宿主()
        自身.读状态()
        自身.盯高亮()
        # 按版面依次放入页头、页签、槽位、详情和卡片
        页面子=[]
        if 自身.显示主列表:
            页面子.append(自身.计算页头())
        if 自身.显示主列表 and len(自身.标签表)>0:
            页面子.append(自身.计算页签())
        if not 自身.在已安装:
            页面子.append(div({
                'data-dsh-css':样式模块,'class':'tabPanel',
                'role':'tabpanel','id':'plugins-panel-'+自身.标签,
            },自身.规格.渲染槽('plugins.tab',{
                'install':自身.规格.从标签安装,'openPackage':自身.打开包名,
            },{'only':自身.标签})))
        if 自身.显示更多:
            页面子.append(自身.计算更多头())
        if 自身.已安装卡片 and not 自身.已载:
            页面子.append(自身.计算占位面板())
        if not 自身.显示卡片 and 自身.状态.状态=='error' and not 自身.刷新中:
            页面子.append(自身.计算失败块())
        if 自身.在已安装 and 自身.已载 and 自身.打开包 is not None and 自身.打开行 is not None:
            页面子.append(行详情({
                'pkg':自身.打开包,'row':自身.打开行,
                'form':自身.表单于(自身.打开行.行标识),
                'resolveText':自身.规格.解析文本,'renderSlot':自身.规格.渲染槽,
                'onBack':自身.包回层(自身.打开包,自身.打开包在更多),
            }))
        if 自身.在已安装 and 自身.已载 and 自身.打开包 is not None and 自身.打开行 is None:
            页面子.append(自身.取坑('详情'))
        if 自身.在已安装 and 自身.已载 and 自身.打开条目 is not None:
            页面子.append(条目详情({
                'item':自身.打开条目,
                'form':自身.表单于(自身.打开条目.标识),
                'renderSlot':自身.规格.渲染槽,
                'onBack':自身.列表回层(),
            }))
        if 自身.已载 and 自身.已安装卡片:
            页面子.append(自身.计算已安装面板())
        if 自身.显示卡片:
            激活块=自身.计算激活块()
            if 激活块 is not None:
                页面子.append(激活块)
        # 忙时标上 aria-busy，再交出整页
        根属性={'class':'page','data-dsh-css':样式模块,'data-plugin-panel':''}
        if 自身.忙:
            根属性['aria-busy']='true'
        return section(根属性,*页面子)

    def 盯高亮(自身):
        '高亮只在一段时间内压着页签，必须有人把它清掉'
        if 自身.状态.高亮 is None:
            if 自身.高亮定时 is not None:
                自身.高亮定时()
                自身.高亮定时=None
            return
        if 自身.高亮定时 is None:
            自身.高亮定时=线程调度器.排期(高亮毫秒,自身.规格.清高亮)

    def 计算页头(自身)->元素:
        '标题、刷新与添加插件'
        # 说明钮，刷新中换成进行中的点
        规格=自身.规格
        说明钮=按钮(
            图标=描边图标集.信息描边({'size':11}),
            变体='ghost',尺寸='sm',附加类='infoButton',
            无障碍名='插件说明',
            额外属性={'data-dsh-css':样式模块,'data-plugin-info':''},
        )
        具额外={}
        if not 自身.在已安装:
            具额外['hidden']=''
        包图子=[]
        if 自身.刷新中:
            包图子.append(状态点标记(状态='ongoing',边长=18))
        else:
            包图子.append(具名图标.刷新16({'size':16}))
        刷新钮=button({
            'type':'button',
            'class':'iconButton',
            'data-dsh-css':样式模块,
            'data-plugin-refresh':'',
            'aria-label':'刷新',
            'aria-busy':'true' if 自身.刷新中 else 'false',
            'disabled':not 自身.已载 or 自身.刷新中,
            '被点击时':自身.点击_刷新按钮,
        },span({'class':'iconWrap','data-dsh-css':样式模块,'aria-hidden':'true'},*包图子))
        # 没在安装时放菜单，正在安装就改成查看任务
        具子=[刷新钮]
        if 自身.状态.安装.请求标识 is None:
            具子.append(自身.取坑('菜单'))
        else:
            具子.append(按钮(
                '查看安装任务',
                变体='primary',尺寸='sm',附加类='addButton',
                图标=具名图标.加号16({'size':13}),禁用=not 自身.已载,
                按下=规格.打开安装,
            ))
        # 标题和工具条拼成页头
        return header({
            'data-dsh-css':样式模块,'class':'pageHead','data-window-drag':'',
        },div({'data-dsh-css':样式模块,'class':'pageHeading'},
            h1({'data-dsh-css':样式模块,'class':'pageTitle'},'插件'),
            div({'class':'pageIntro','data-dsh-css':样式模块},
                span({},'安装、启用和配置插件'),
                说明钮,
            ),
        ),div({'data-dsh-css':样式模块,'class':'toolbar',**具额外},*具子))

    def 计算页签(自身)->元素:
        '已安装与贡献的页'
        return div({'data-dsh-css':样式模块,'class':'pageTabs'},自身.取坑('页签'))

    def 计算更多头(自身)->元素:
        '实验性插件的更多列表标题与返回'
        return header({
            'data-dsh-css':样式模块,'class':'moreHead','data-window-drag':'',
        },按钮(
            图标=具名图标.左chevron14({'size':20}),
            尺寸='sm',附加类='moreBack',按下=自身.回列表,
        ),h1({'data-dsh-css':样式模块,'class':'pageTitle'},'实验性插件'))

    def 计算占位面板(自身)->元素:
        '首屏的骨架卡或不可用说明'
        面板子=[]
        if 自身.状态.状态=='loading':
            面板子.append(列表骨架({'label':'正在读取插件…'}))
        if 自身.状态.状态=='unavailable':
            面板子.append(p({
                'data-dsh-css':样式模块,'class':'status statusWithDot','role':'status',
            },状态点标记(状态='idle'),'本部署没有可管理的 profile，无法安装或启停插件。'))
        return div({'data-dsh-css':样式模块,'class':'installedPanel'},*面板子)

    def 计算已安装面板(自身)->元素:
        '空列表或三组卡片'
        # 全空且没出错时只留一句空态
        账本=自身.账本
        if len(账本.条目)==0 and len(自身.官方)==0 and len(自身.我的)==0 and 自身.状态.状态!='error':
            return div({'data-dsh-css':样式模块,'class':'installedPanel'},
                p({'data-dsh-css':样式模块,'class':'empty'},'还没有安装任何插件。'),
            )
        # 更多页只铺一组，否则分成内置、实验和已安装
        面板子=[]
        if 自身.显示更多:
            卡列=[自身.画包卡(包,True) for 包 in 自身.更多]
            面板子.append(section({
                'data-dsh-css':样式模块,'class':'group',
                'data-plugin-scope':'global','data-plugin-group':'more',
            },ul({'data-dsh-css':样式模块,'class':'cards'},*卡列)))
        else:
            基本卡=[条目卡片({
                'item':项,
                'renderSlot':自身.规格.渲染槽,
                'onOpen':自身.开条目(项.标识),
            }) for 项 in 账本.条目]
            基本组=自身.画组('basic','内置插件配置',基本卡,False)
            实验组=自身.画组('extensions','实验性插件',
                [自身.画包卡(包,False) for 包 in 自身.扩展],len(自身.更多)>0)
            组合组=自身.画组('bundles','已安装插件',
                [自身.画包卡(包,False) for 包 in 自身.我的],False)
            if 基本组 is not None:
                面板子.append(基本组)
            if 实验组 is not None:
                面板子.append(实验组)
            if 组合组 is not None:
                面板子.append(组合组)
        # 刷新失败时把失败块补在卡片后面
        if 自身.状态.状态=='error' and not 自身.刷新中:
            面板子.append(自身.计算失败块())
        return div({'data-dsh-css':样式模块,'class':'installedPanel'},*面板子)

    def 画组(自身,身份:str,标题:str,卡片:list,有更多:bool)->元素|None:
        '一组卡片。实验组还可以去更多'
        if len(卡片)==0 and not 有更多:
            return None
        头子=[h3({'data-dsh-css':样式模块,'class':'groupTitle'},标题)]
        if 有更多:
            头子.append(按钮('更多',尺寸='sm',附加类='groupMore',按下=自身.去更多))
        组子=[div({'data-dsh-css':样式模块,'class':'groupHead'},*头子)]
        if len(卡片)>0:
            组子.append(ul({'data-dsh-css':样式模块,'class':'cards'},*卡片))
        return section({
            'data-dsh-css':样式模块,'class':'group',
            'data-plugin-scope':'global','data-plugin-group':身份,
        },*组子)

    def 画包卡(自身,包:组合包快照,来自更多:bool)->元素:
        '一张组合包卡片。打开与启停的闭包捕获这一轮的包'

        def 打开(_事件:object=None):
            '打开详情'
            自身.激活=None
            自身.规格.设视图(组合包视图(名称=包.名称,来自更多=来自更多))

        def 开关改(启用:bool):
            '启停，启用时记下引导'
            自身.激活=包.名称 if 启用 else None
            自身.规格.设启用(包.名称,启用)

        return 包卡片({
            'pkg':包,'resolveText':自身.规格.解析文本,
            'busy':自身.包忙(自身.状态,包),
            'highlighted':(自身.状态.高亮==包.名称),
            'onOpen':打开,'onSetEnabled':开关改,
            '失败源':自身.包图标失败.get(包.名称),
            '记失败':自身.记包图标失败(包.名称),
        })

    def 记包图标失败(自身,包名:str)->可调用:
        '记下这一张卡的图标失败地址，下一轮画默认稿'
        def 记(地址:str|None):
            '记地址并重画整页'
            自身.包图标失败[包名]=地址
            自身.刷新()
        return 记

    def 计算激活块(自身)->object|None:
        '刚启用的包，给一块引导。安装对话框开着时让位'
        激活包=None
        for 包 in 自身.列出:
            if 包.名称==自身.激活 and 包.启用 is True and not 自身.状态.忙(包.名称):
                激活包=包
                break
        if 激活包 is None or 自身.状态.安装.打开 is True:
            return None
        return 自身.规格.渲染槽('plugins.bundle.activation',{
            'packageName':激活包.名称,'onDismiss':自身.关掉引导,
            'onOpenDetails':自身.打开激活详情(激活包.名称,自身.显示更多),
        },{'entryKey':激活包.名称})

    def 计算失败块(自身)->元素:
        '刷新失败的一句和重试按钮'
        句='刷新失败，请重试' if 自身.状态.刷新状态=='failed' else '可能由于网络问题，无法读取全部插件'
        return div({'data-dsh-css':样式模块,'class':'failure'},
            p({'data-dsh-css':样式模块,'class':'statusWithDot','role':'alert'},
                状态点标记(状态='error'),句),
            按钮('重试',变体='outline',尺寸='sm',按下=自身.规格.刷新插件),
        )
