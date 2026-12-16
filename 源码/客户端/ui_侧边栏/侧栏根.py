'侧栏列：整棵描述每轮重算，收起落定后才落到轨布局'
from pywebbridge.元素 import button,div,kbd,nav,span,text
from ..ui_基础界面组件 import 组件
from ..ui_基础界面组件 import 悬停提示,新锚名
from ..ui_基础界面组件 import 鱼形画稿
from ...工具.线程调度 import 排期#收起落定的定时走进程内定时堆
from .样式_侧栏根 import 样式模块,所有样式
from .侧栏规格 import 画描边图标,左栏路径,新聊路径,并入,取活动,面板行,读侧栏根规格,侧栏变了,快捷键变了,布局变了

__all__=[
    '侧栏根','样式模块','所有样式',
]

#宽内容淡出 150 毫秒后卸下。滚动条显隐由样式的 hover 负责，Python 不参与
收起落定毫秒=150

################################ 侧栏列 ################################

class 侧栏根(组件):
    '侧栏列。宽态淡出后落到轨。根是整列，类名与宽度每轮写进描述'
    __样式表__=所有样式
    需要页面能力=True#收起落定的定时与宿主窗标题都走窄门面
    __监听事件__=(侧栏变了,快捷键变了,布局变了)#面板清单、快捷键或当前面板变了就重算

    def __init__(自身,属性):
        '只存这一列的宽态和收起落定'
        super().__init__(属性)
        自身.已落定=None
        自身.收起记号=None
        自身.落定计时=None
        自身.曾宽=None
        自身.上次宽=0
        自身.属性宽=0
        自身.收起=False
        自身.宽=True
        自身.切换文=''
        自身.宿主窗标题=None
        自身.宿主达尔文=None
        自身.规格=None
        自身.规格源=None
        自身.能力=None
        #两个 fallback 必须跨轮同一对象：槽位包裹按对象身份判断要不要重画，
        #每轮新造的描述会让它每轮都判成变了，整片重建品牌区，连带丢焦点与滚动
        自身.轨鱼=鱼形画稿(24)
        自身.品牌鱼=鱼形画稿(24)
        #锚名一次算定：锚元素与气泡必须写同一个字符串
        自身.切换锚名=新锚名('侧栏切换')
        自身.新建锚名=新锚名('侧栏新建')
        自身.悬停键=None#这一轮指针停在哪个按钮上，决定哪条提示打开

    def 取规格(自身):
        '份额整份换过才重读'
        if 自身.规格源 is 自身.属性:
            return 自身.规格
        自身.规格=读侧栏根规格(自身.属性)
        自身.规格源=自身.属性
        return 自身.规格

    def 认宿主(自身,规格):
        '宿主窗的标题栏与平台只读一次'
        if 自身.宿主窗标题 is not None:
            return
        根节点=规格.页面能力.页面根节点()
        自身.宿主窗标题=根节点.hasAttribute('data-windows-titlebar')
        自身.宿主达尔文=根节点.getAttribute('data-platform')=='darwin'

    def 推进收起(自身,规格):
        '收起记号变了才开始淡出与落定。落定后子节点才换成轨布局'
        if 自身.已落定 is None:
            自身.已落定=自身.收起
            自身.收起记号=自身.收起
            自身.曾宽=not 自身.收起
            自身.上次宽=自身.属性宽
        elif 自身.收起记号 is not 自身.收起:
            if 自身.落定计时 is not None:
                自身.落定计时()
                自身.落定计时=None
            自身.收起记号=自身.收起
            if 自身.收起 is not True:
                自身.已落定=False
            else:
                自身.落定计时=排期(
                    收起落定毫秒,自身.落定)
        if 自身.收起 is not True:
            自身.曾宽=True
            自身.上次宽=自身.属性宽

    def 落定(自身):
        '宽内容已经卸下，轨布局从这里开始'
        自身.落定计时=None
        自身.已落定=True
        自身.刷新()

    def 计算宽(自身):
        '原生标题栏只在展开时保留宽内容，其余要等淡出落定'
        if 自身.宿主窗标题:
            自身.宽=not 自身.收起
            return
        自身.宽=not 自身.收起 or not 自身.已落定

    def 根类名(自身):
        '收起、淡出与落定各有自己的类名'
        段=['root']
        if 自身.收起 or 自身.宽 is not True:
            段.append('collapsed')
            if 自身.曾宽:
                段.append('railIn')
        if 自身.收起 and 自身.宽:
            段.append('fading')
        return ' '.join(段)

    def 根样式(自身):
        '宽度只在宽态出现，收起动画里用上一次的宽'
        if 自身.宽 is not True:
            return None
        宽值=自身.上次宽 if 自身.收起 else 自身.属性宽
        #宽度可以是像素数，也可以是样式算出来的表达式（抽屉里要按视口夹紧）
        if type(宽值) is str:
            return {'width':宽值}
        return {'width':str(宽值)+'px'}

    def 子组件(自身):
        '两颗按钮的说明。锚名与按钮上写的是同一个字符串'
        规格=自身.取规格()
        方位='bottom' if 自身.宿主窗标题 else 'right'
        return (
            ('切换提示',悬停提示,{
                '锚名':自身.切换锚名,
                '标签':'打开侧边栏' if 规格.收起 else '收起侧边栏',
                '快捷键':tuple(规格.切换快捷键.键列),
                '方位':方位,
                '打开':自身.悬停键=='切换',
            }),
            ('新建提示',悬停提示,{
                '锚名':自身.新建锚名,
                '标签':'新建会话',
                '快捷键':tuple(规格.新建快捷键.键列),
                '方位':方位,
                '打开':自身.悬停键=='新建',
            }),
        )

    def 悬停(自身,悬停键名):
        '指针进来或出去。只有键变了才刷新'
        if 自身.悬停键==悬停键名:
            return
        自身.悬停键=悬停键名
        自身.刷新()

    def 进入切换(自身,事件=None):
        '指针停在切换钮上'
        自身.悬停('切换')

    def 进入新建(自身,事件=None):
        '指针停在新会话钮上'
        自身.悬停('新建')

    def 离开(自身,事件=None):
        '指针离开按钮'
        自身.悬停(None)

    def 计算轨标记(自身,规格):
        '轨上的鱼标。槽位给了标记就用槽位的'
        子=[]
        并入(子,规格.渲染槽(
            'sidebar.brand.mark',
            {'size':24},
            {'fallback':自身.轨鱼},
        ))
        return 轨标记(*子)

    def 计算切换钮(自身,规格,宽):
        '展开或收起侧栏。轨上多了鱼标与可选徽标'
        子=[自身.计算轨标记(规格)]
        子.append(画描边图标(
            左栏路径,
            16 if 宽 or 自身.宿主窗标题 else 18,
            1,
            'panelIcon',
            样式模块,
        ))
        if 宽 is not True:
            并入(子,规格.渲染槽(
                'sidebar.toggle.badge',{}))
        return 切换按钮(
            自身.切换文,
            规格.切换快捷键.无障碍,
            自身.切换锚名,
            子,
            自身.点击_切换按钮,
            自身.进入切换,
            自身.离开,
        )

    def 计算身份(自身,规格):
        '鱼标与名字两格。各自槽位可以换成别的'
        鱼子=[]
        并入(鱼子,规格.渲染槽(
            'sidebar.brand.mark',
            {'size':24},
            {'fallback':自身.品牌鱼},
        ))
        #槽位没给名字时，有构建版本就带上版本，没有就只写本地构建
        if 规格.构建版本 is None:
            回退名=span(
                {'class':'fallbackBrandName','data-dsh-css':样式模块},
                text('DSH 本地构建'),
            )
        else:
            回退名=span(
                {'class':'localBuildBrand','data-dsh-css':样式模块},
                span(
                    {'class':'localBuildTitle','data-dsh-css':样式模块},
                    text('DSH 本地构建'),
                ),
                span(
                    {'class':'buildVersion','data-dsh-css':样式模块},
                    text(规格.构建版本),
                ),
            )
        名子=[]
        并入(名子,规格.渲染槽(
            'sidebar.brand.name',
            {'size':24},
            {'fallback':回退名},
        ))
        return 品牌身份(鱼子,名子)

    def 计算品牌(自身,规格):
        '达尔文上品牌只是拖动面，其余平台点它开新会话'
        身份=自身.计算身份(规格)
        if 自身.宿主达尔文:
            return 品牌拖动面(身份)
        return 品牌按钮(身份,规格.新建快捷键.无障碍,自身.点击_新建按钮)

    def 计算新建钮(自身,规格,宽):
        '新建会话。宽态带标签与快捷键，轨上只留图形'
        内子=[画描边图标(
            新聊路径,
            14 if 宽 else (16 if 自身.宿主窗标题 else 18),
            1.3 if 宽 else 1,
            None,
            None,
        )]
        if 宽:
            内子.append(span(
                {'class':'newSessionLabel wide','data-dsh-css':样式模块},
                text('新会话'),
            ))
        子=[span(
            {'class':'newSessionLabelMask','data-dsh-css':样式模块},
            span(
                {'class':'newSessionContent','data-dsh-css':样式模块},
                *内子,
            ),
        )]
        #键帽里的加号是分隔，其余每个键一颗 kbd
        if 宽 and len(规格.新建快捷键.键列)>0:
            帽描述=[]
            for 键名 in 规格.新建快捷键.键列:
                if 键名=='+':
                    类名='separator'
                else:
                    类名='key'
                帽描述.append(kbd({'class':类名},text(键名)))
            子.append(span(
                {'class':'newSessionShortcut','data-dsh-css':样式模块,
                    'aria-hidden':'true'},
                span({'class':'keys'},*帽描述),
            ))
        return 新建会话按钮(
            宽,
            规格.新建快捷键.无障碍,
            自身.新建锚名,
            子,
            自身.点击_新建按钮,
            自身.进入新建,
            自身.离开,
        )

    def 计算主面板(自身,规格,宽):
        '主面板名单。一条都没有时不画这一层'
        钮列=[]
        for 面板 in 规格.面板表:
            图标=规格.渲染槽(
                'sidebar.panellist',
                {
                    'size':16 if 宽 else 18,
                    'active':取活动(规格.活动表,面板.标识),
                },
                {'only':面板.标识},
            )
            行=面板行(
                标识=面板.标识,
                标签=面板.标签,
                是否宽栏=宽,
                选中=取活动(规格.活动表,面板.标识),
                图标=图标,
                选择=规格.选面板,
            )
            钮列.append(行.计算按钮())
        if len(钮列)==0:
            return None
        return 面板列表(钮列)

    def 计算区域(自身,规格,宽):
        '浏览区席位。席位自己管内容'
        子=[]
        并入(子,规格.渲染槽('sidebar.workspaces',{
            'wide':宽,
            'expandSidebar':自身.展开侧栏,
        }))
        return 浏览区(*子)

    def 计算脚区(自身,规格,宽):
        '动作与设置两排。各自席位可以空着'
        动作子=[]
        并入(动作子,规格.渲染槽(
            'sidebar.footer.action',{'wide':宽}))
        设置子=[]
        并入(设置子,规格.渲染槽(
            'sidebar.settings',{'wide':宽}))
        return 脚区(动作子,设置子)

    def 渲染(自身):
        '标题带、品牌行、新建会话、面板、浏览区与脚区'
        规格=自身.取规格()
        自身.能力=规格.页面能力
        自身.属性宽=规格.宽度
        自身.收起=规格.收起
        自身.认宿主(规格)
        自身.切换文='打开侧边栏' if 自身.收起 else '收起侧边栏'
        自身.推进收起(规格)
        自身.计算宽()
        宽=自身.宽
        切换钮=自身.计算切换钮(规格,宽)
        #达尔文把切换钮放进标题拖动带，其它平台和品牌放在同一行
        列子=[]
        if 自身.宿主达尔文:
            列子.append(div({
                'class':'topStrip',
                'data-dsh-css':样式模块,
                'data-window-drag':'true',
            },切换钮))
        行子=[]
        if 宽:
            行子.append(自身.计算品牌(规格))
        if 自身.宿主达尔文 is not True:
            行子.append(切换钮)
        列子.append(div({
            'class':'logoRow',
            'data-dsh-css':样式模块,
            'data-window-drag':'true',
        },*行子))
        列子.append(自身.计算新建钮(规格,宽))
        面板列=自身.计算主面板(规格,宽)
        if 面板列 is not None:
            列子.append(面板列)
        列子.append(自身.计算区域(规格,宽))
        列子.append(自身.计算脚区(规格,宽))
        列子.append(自身.取坑('切换提示'))
        列子.append(自身.取坑('新建提示'))
        return div({
            'class':自身.根类名(),
            'data-dsh-css':样式模块,
        },*列子,样式=自身.根样式())

    def 点击_切换按钮(自身,事件=None):
        '展开或收起侧栏'
        自身.规格.开关侧栏()

    def 点击_新建按钮(自身,事件=None):
        '开始新会话'
        自身.规格.开新会话()

    def 展开侧栏(自身):
        '收起时，轨上的浏览区请求展开'
        if 自身.收起 is not True:
            return
        自身.规格.开关侧栏()

    def 拆除(自身):
        '停掉落定计时，再走基类'
        if 自身.落定计时 is not None:
            自身.落定计时()
            自身.落定计时=None
        super().拆除()


################################ 侧栏的零件 ################################

class 轨标记(span):
    '轨上的鱼标。槽位给了标记就用槽位的'

    def __init__(自身,*子节点):
        super().__init__({
            'class':'railMark',
            'data-dsh-css':样式模块,
            'aria-hidden':'true',
        },*子节点)


class 切换按钮(button):
    '展开或收起侧栏。轨上多了鱼标与可选徽标'

    def __init__(自身,标签,快捷键无障碍,锚名,子节点,点击,指针进入,指针离开):
        super().__init__({
            'class':'iconButton toggle',
            'data-dsh-css':样式模块,
            'type':'button',
            'aria-label':标签,
            'aria-keyshortcuts':快捷键无障碍,
            'data-sidebar-toggle':'',
            '被点击时':点击,
            '指针进入时':指针进入,
            '指针离开时':指针离开,
        },*子节点,样式={'anchor-name':锚名})


class 品牌身份(span):
    '鱼标与名字两格'

    def __init__(自身,鱼子,名子):
        super().__init__(
            {'class':'brandIdentity','data-dsh-css':样式模块,
                'aria-hidden':'true'},
            span({'class':'brandMark','data-dsh-css':样式模块},*鱼子),
            span({'class':'brandName','data-dsh-css':样式模块},*名子),
        )


class 品牌拖动面(span):
    '达尔文上品牌只是拖动面'

    def __init__(自身,身份):
        super().__init__({'class':'brand wide','data-dsh-css':样式模块},身份)


class 品牌按钮(button):
    '其余平台点品牌开新会话'

    def __init__(自身,身份,快捷键无障碍,点击):
        super().__init__({
            'class':'brand wide',
            'data-dsh-css':样式模块,
            'type':'button',
            'aria-label':'新建会话',
            'aria-keyshortcuts':快捷键无障碍,
            '被点击时':点击,
        },身份)


class 新建会话按钮(button):
    '新建会话。宽态带标签与快捷键，轨上只留图形'

    def __init__(自身,宽,快捷键无障碍,锚名,子节点,点击,指针进入,指针离开):
        super().__init__({
            'class':'newSession',
            'data-dsh-css':样式模块,
            'type':'button',
            'aria-label':'新建会话',
            'aria-keyshortcuts':快捷键无障碍,
            'data-sidebar-new':'',
            '被点击时':点击,
            '指针进入时':指针进入,
            '指针离开时':指针离开,
        },*子节点,样式={'anchor-name':锚名})


class 面板列表(nav):
    '主面板名单'

    def __init__(自身,钮列):
        super().__init__({
            'class':'panelList',
            'data-dsh-css':样式模块,
            'aria-label':'全局面板',
        },*钮列)


class 浏览区(div):
    '浏览区席位。席位自己管内容'

    def __init__(自身,*子节点):
        super().__init__(
            {'class':'regionArea','data-dsh-css':样式模块},
            *子节点,
        )


class 脚区(div):
    '动作与设置两排。各自席位可以空着'

    def __init__(自身,动作子,设置子):
        super().__init__(
            {'class':'footArea','data-dsh-css':样式模块},
            div(
                {'class':'footerActions','data-dsh-css':样式模块},
                *动作子,
            ),
            div(
                {'class':'settingsArea','data-dsh-css':样式模块},
                *设置子,
            ),
        )
